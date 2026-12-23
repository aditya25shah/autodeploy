import json
from datetime import UTC, datetime

from fastapi import APIRouter, Depends, Header, HTTPException, Request, status
from sqlalchemy.orm import Session

from app.core.config import settings
from app.core.database import get_db
from app.core.security import decrypt_secret, verify_github_signature
from app.models.models import AppSettings, PipelineExecution, Repository
from app.services.deployment_service import execute_deployment
from app.services.pipeline_service import (
    add_log,
    create_pipeline_execution,
    dispatch_to_github_actions,
)

router = APIRouter(prefix="/webhooks", tags=["Webhooks"])


def _resolve_webhook_secret(db: Session, repo: Repository | None) -> str:
    if repo:
        user_settings = db.query(AppSettings).filter(AppSettings.user_id == repo.user_id).first()
        if user_settings and user_settings.encrypted_webhook_secret:
            secret = decrypt_secret(user_settings.encrypted_webhook_secret)
            if secret:
                return secret
    return settings.GITHUB_WEBHOOK_SECRET


@router.post("/github")
async def github_webhook(
    request: Request,
    x_github_event: str | None = Header(default=None),
    x_hub_signature_256: str | None = Header(default=None),
    x_github_delivery: str | None = Header(default=None),
    db: Session = Depends(get_db),
):
    raw_body = await request.body()

    try:
        payload = json.loads(raw_body.decode("utf-8"))
    except (ValueError, UnicodeDecodeError):
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Invalid JSON payload.")

    repo_full_name = ((payload.get("repository") or {}).get("full_name") or "").strip()
    repo = None
    if repo_full_name:
        repo = db.query(Repository).filter(Repository.full_name == repo_full_name).first()

    secret = _resolve_webhook_secret(db, repo)
    if not secret:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Webhook secret is not configured on the server.",
        )

    if not verify_github_signature(raw_body, x_hub_signature_256, secret):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid webhook signature.",
        )

    event = (x_github_event or "").lower()

    if event == "ping":
        return {"status": "ok", "event": "ping", "delivery": x_github_delivery, "repository": repo_full_name}

    if not repo:
        return {
            "status": "ignored",
            "reason": f"Repository '{repo_full_name}' is not connected in AutoDeploy.",
            "event": event,
        }

    # Handle GitHub push events
    if event == "push":
        ref = payload.get("ref", "")
        if not ref.startswith("refs/heads/"):
            return {"status": "ignored", "reason": f"Non-branch ref '{ref}' ignored."}

        branch = ref.replace("refs/heads/", "", 1)
        if repo.deploy_branch and branch != repo.deploy_branch:
            return {
                "status": "ignored",
                "reason": f"Push to '{branch}' ignored; configured deploy branch is '{repo.deploy_branch}'.",
            }

        head_commit = payload.get("head_commit") or {}
        commit_sha = head_commit.get("id") or payload.get("after") or ""
        commit_message = (head_commit.get("message") or "Push event").splitlines()[0]
        commit_author = (head_commit.get("author") or {}).get("name") or (payload.get("pusher") or {}).get("name") or "unknown"

        if not commit_sha or set(commit_sha) == {"0"}:
            return {"status": "ignored", "reason": "Branch deletion event ignored."}

        execution = create_pipeline_execution(
            db=db,
            repo=repo,
            commit_sha=commit_sha,
            commit_message=commit_message,
            commit_author=commit_author,
            branch=branch,
            trigger="push",
        )
        add_log(
            db,
            execution.id,
            f"Received verified GitHub push webhook (delivery {x_github_delivery or 'n/a'}) for {repo.full_name}@{branch}.",
            level="INFO",
            stage_key="system",
        )
        db.commit()

        dispatched, dispatch_msg = await dispatch_to_github_actions(db, execution, repo)
        return {
            "status": "accepted",
            "pipeline_id": execution.id,
            "repository": repo.full_name,
            "branch": branch,
            "commit_sha": commit_sha,
            "workflow_dispatched": dispatched,
            "dispatch_message": dispatch_msg,
        }

    # Handle GitHub workflow_run events (real status sync from GitHub Actions)
    if event == "workflow_run":
        action = payload.get("action", "")
        run = payload.get("workflow_run") or {}
        run_id = str(run.get("id", ""))
        head_sha = run.get("head_sha", "")
        head_branch = run.get("head_branch", "")
        conclusion = (run.get("conclusion") or "").lower()
        run_status = (run.get("status") or "").lower()
        html_url = run.get("html_url") or ""

        pipeline = None
        if run_id:
            pipeline = db.query(PipelineExecution).filter(PipelineExecution.github_run_id == run_id).first()
        if not pipeline and head_sha:
            pipeline = (
                db.query(PipelineExecution)
                .filter(PipelineExecution.repository_id == repo.id, PipelineExecution.commit_sha == head_sha)
                .order_by(PipelineExecution.id.desc())
                .first()
            )
        if not pipeline and action == "requested":
            pipeline = create_pipeline_execution(
                db=db,
                repo=repo,
                commit_sha=head_sha or "HEAD",
                commit_message=(run.get("head_commit") or {}).get("message", "GitHub Actions workflow"),
                commit_author=(run.get("actor") or {}).get("login", "github-actions"),
                branch=head_branch or repo.deploy_branch,
                trigger="webhook",
            )

        if not pipeline:
            return {"status": "ignored", "reason": "No matching pipeline found for workflow_run."}

        pipeline.github_run_id = run_id or pipeline.github_run_id
        pipeline.github_run_url = html_url or pipeline.github_run_url

        now = datetime.now(UTC)
        if run_status == "in_progress":
            pipeline.status = "running"
            repo.deployment_status = "running"
            add_log(db, pipeline.id, f"GitHub Actions run #{run_id} is in progress.", level="INFO", stage_key="system")
        elif run_status == "completed":
            pipeline.finished_at = now
            if conclusion == "success":
                for stage in pipeline.stages:
                    if stage.key != "deploy" and stage.status in ("pending", "running"):
                        stage.status = "success"
                        stage.finished_at = now
                pipeline.status = "success"
                add_log(db, pipeline.id, f"GitHub Actions run #{run_id} succeeded.", level="SUCCESS", stage_key="system")
                if repo.auto_deploy:
                    db.commit()
                    await execute_deployment(db, pipeline, repo)
            else:
                pipeline.status = "failed"
                pipeline.deployment_status = "blocked"
                repo.deployment_status = "failed"
                for stage in pipeline.stages:
                    if stage.key == "deploy":
                        stage.status = "blocked"
                        stage.summary = f"Blocked because workflow concluded with '{conclusion}'"
                add_log(
                    db,
                    pipeline.id,
                    f"GitHub Actions run #{run_id} concluded with '{conclusion}'. Deployment blocked.",
                    level="ERROR",
                    stage_key="system",
                )

        db.commit()
        return {"status": "synced", "pipeline_id": pipeline.id, "conclusion": conclusion}

    return {"status": "ignored", "event": event}
