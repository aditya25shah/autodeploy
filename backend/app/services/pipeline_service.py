from datetime import UTC, datetime

from sqlalchemy.orm import Session

from app.core.security import decrypt_secret
from app.models.models import (
    GitHubAccount,
    PipelineExecution,
    PipelineLog,
    PipelineStage,
    Repository,
)
from app.services.deployment_service import execute_deployment
from app.services.github_service import GitHubAPIError, GitHubService

PIPELINE_STAGES_DEFINITION = [
    ("checkout", "Source Checkout"),
    ("dependencies", "Dependency Installation"),
    ("testing", "Automated Testing"),
    ("quality", "Code Quality Checks"),
    ("docker_build", "Docker Build"),
    ("deploy", "Deployment"),
]


def _utcnow() -> datetime:
    return datetime.now(UTC)


def add_log(
    db: Session,
    pipeline_id: int,
    message: str,
    level: str = "INFO",
    stage_key: str = "system",
) -> PipelineLog:
    entry = PipelineLog(
        pipeline_id=pipeline_id,
        stage_key=stage_key,
        level=level.upper(),
        message=message,
        timestamp=_utcnow(),
    )
    db.add(entry)
    return entry


def create_pipeline_execution(
    db: Session,
    repo: Repository,
    commit_sha: str,
    commit_message: str = "",
    commit_author: str = "",
    branch: str | None = None,
    trigger: str = "push",
) -> PipelineExecution:
    target_branch = branch or repo.deploy_branch or repo.default_branch or "main"
    execution = PipelineExecution(
        repository_id=repo.id,
        commit_sha=commit_sha or "HEAD",
        commit_message=commit_message or "Manual pipeline execution",
        commit_author=commit_author or "system",
        branch=target_branch,
        trigger=trigger,
        status="queued",
        deployment_status="pending",
        started_at=_utcnow(),
    )
    db.add(execution)
    db.flush()

    for idx, (key, name) in enumerate(PIPELINE_STAGES_DEFINITION):
        stage = PipelineStage(
            pipeline_id=execution.id,
            order_index=idx,
            key=key,
            name=name,
            status="pending",
            summary="",
        )
        db.add(stage)

    repo.last_commit_sha = execution.commit_sha
    repo.last_commit_message = execution.commit_message
    repo.last_commit_author = execution.commit_author
    repo.deployment_status = "queued"

    add_log(
        db,
        execution.id,
        f"Pipeline #{execution.id} queued for {repo.full_name}@{target_branch} ({execution.commit_sha[:7]}) via {trigger}.",
        level="INFO",
        stage_key="system",
    )
    db.commit()
    db.refresh(execution)
    return execution


async def dispatch_to_github_actions(
    db: Session,
    pipeline: PipelineExecution,
    repo: Repository,
) -> tuple[bool, str]:
    """Attempt to dispatch the configured GitHub Actions workflow using the user's connected GitHub token."""
    gh_account = db.query(GitHubAccount).filter(GitHubAccount.user_id == repo.user_id).first()
    if not gh_account:
        msg = "No GitHub account connected. Connect GitHub in Settings to dispatch workflows automatically."
        add_log(db, pipeline.id, msg, level="WARN", stage_key="system")
        db.commit()
        return False, msg

    token = decrypt_secret(gh_account.encrypted_access_token)
    if not token:
        msg = "Stored GitHub token could not be decrypted. Please reconnect your GitHub account."
        add_log(db, pipeline.id, msg, level="ERROR", stage_key="system")
        db.commit()
        return False, msg

    service = GitHubService(access_token=token)
    try:
        await service.dispatch_workflow(
            full_name=repo.full_name,
            workflow_file=repo.workflow_file or "autodeploy-ci.yml",
            ref=pipeline.branch,
            inputs={
                "pipeline_id": str(pipeline.id),
                "branch": pipeline.branch,
            },
        )
        pipeline.status = "running"
        repo.deployment_status = "running"
        add_log(
            db,
            pipeline.id,
            f"Dispatched GitHub Actions workflow '{repo.workflow_file}' on branch '{pipeline.branch}'.",
            level="INFO",
            stage_key="checkout",
        )
        db.commit()
        return True, "Workflow dispatched to GitHub Actions"
    except GitHubAPIError as exc:
        msg = f"GitHub Actions dispatch failed ({exc.status_code}): {exc.message}"
        add_log(db, pipeline.id, msg, level="WARN", stage_key="system")
        db.commit()
        return False, msg


async def apply_stage_update(
    db: Session,
    pipeline: PipelineExecution,
    stage_key: str,
    stage_status: str,
    summary: str = "",
    log_level: str = "INFO",
    log_message: str = "",
    duration_seconds: float | None = None,
    github_run_id: str | None = None,
    github_run_url: str = "",
    finish_pipeline: bool = False,
    trigger_deploy: bool = False,
) -> PipelineExecution:
    now = _utcnow()
    repo = pipeline.repository

    if github_run_id:
        pipeline.github_run_id = github_run_id
    if github_run_url:
        pipeline.github_run_url = github_run_url

    stage = next((s for s in pipeline.stages if s.key == stage_key), None)
    if stage:
        if stage_status == "running" and not stage.started_at:
            stage.started_at = now
        stage.status = stage_status
        if summary:
            stage.summary = summary
        if duration_seconds is not None:
            stage.duration_seconds = duration_seconds
        if stage_status in ("success", "failed", "skipped", "blocked"):
            stage.finished_at = now
            if stage.started_at and stage.duration_seconds is None:
                started = stage.started_at
                if started.tzinfo is None:
                    started = started.replace(tzinfo=UTC)
                stage.duration_seconds = round((now - started).total_seconds(), 2)

    if log_message:
        add_log(db, pipeline.id, log_message, level=log_level, stage_key=stage_key)

    # A failed stage immediately marks pipeline failed and blocks deployment
    if stage_status == "failed":
        pipeline.status = "failed"
        pipeline.deployment_status = "blocked"
        pipeline.finished_at = now
        repo.deployment_status = "failed"
        for remaining in pipeline.stages:
            if remaining.status == "pending":
                remaining.status = "blocked" if remaining.key == "deploy" else "skipped"
                remaining.summary = "Blocked by earlier stage failure" if remaining.key == "deploy" else "Skipped due to failure"
        add_log(
            db,
            pipeline.id,
            f"Stage '{stage.name if stage else stage_key}' failed. Downstream deployment is blocked.",
            level="ERROR",
            stage_key=stage_key,
        )
    elif stage_status == "running" and pipeline.status == "queued":
        pipeline.status = "running"
        repo.deployment_status = "running"

    if finish_pipeline and pipeline.status != "failed":
        all_ci_passed = all(
            s.status in ("success", "skipped")
            for s in pipeline.stages
            if s.key != "deploy"
        )
        if all_ci_passed:
            if trigger_deploy and repo.auto_deploy:
                deploy_stage = next((s for s in pipeline.stages if s.key == "deploy"), None)
                if deploy_stage:
                    deploy_stage.status = "running"
                    deploy_stage.started_at = now
                db.commit()
                record = await execute_deployment(db, pipeline, repo)
                if deploy_stage:
                    deploy_stage.finished_at = _utcnow()
                    if record.status == "success":
                        deploy_stage.status = "success"
                        deploy_stage.summary = record.message
                    elif record.status == "skipped":
                        deploy_stage.status = "skipped"
                        deploy_stage.summary = record.message
                    else:
                        deploy_stage.status = "failed"
                        deploy_stage.summary = record.message
            pipeline.status = "success"
            pipeline.finished_at = _utcnow()
        else:
            pipeline.status = "failed"
            pipeline.deployment_status = "blocked"
            pipeline.finished_at = _utcnow()
            repo.deployment_status = "failed"

    if pipeline.started_at and pipeline.finished_at:
        started = pipeline.started_at
        finished = pipeline.finished_at
        if started.tzinfo is None:
            started = started.replace(tzinfo=UTC)
        if finished.tzinfo is None:
            finished = finished.replace(tzinfo=UTC)
        pipeline.duration_seconds = round((finished - started).total_seconds(), 2)

    db.commit()
    db.refresh(pipeline)
    return pipeline
