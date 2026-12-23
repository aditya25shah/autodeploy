from datetime import UTC, datetime

import httpx
from sqlalchemy.orm import Session

from app.core.config import settings
from app.core.security import decrypt_secret
from app.models.models import (
    AppSettings,
    DeploymentRecord,
    PipelineExecution,
    PipelineLog,
    Repository,
)


def _utcnow() -> datetime:
    return datetime.now(UTC)


def _resolve_deploy_hook(db: Session, repo: Repository) -> tuple[str, str, str]:
    """Return (hook_url, provider, target_url) using repo override -> user settings -> server env."""
    user_settings = db.query(AppSettings).filter(AppSettings.user_id == repo.user_id).first()

    repo_hook = decrypt_secret(repo.deploy_hook_url_encrypted) if repo.deploy_hook_url_encrypted else ""
    user_hook = decrypt_secret(user_settings.encrypted_deploy_hook_url) if (user_settings and user_settings.encrypted_deploy_hook_url) else ""
    server_hook = settings.RENDER_DEPLOY_HOOK_URL or settings.DEPLOY_WEBHOOK_URL

    hook_url = repo_hook or user_hook or server_hook
    provider = (user_settings.deploy_provider if user_settings else "") or settings.DEPLOY_PROVIDER or "render"
    target_url = repo.deploy_url or (user_settings.default_deploy_url if user_settings else "") or settings.DEPLOY_TARGET_URL
    return hook_url, provider, target_url


def _add_log(db: Session, pipeline_id: int, level: str, message: str, stage_key: str = "deploy") -> None:
    log = PipelineLog(
        pipeline_id=pipeline_id,
        stage_key=stage_key,
        level=level,
        message=message,
        timestamp=_utcnow(),
    )
    db.add(log)


async def execute_deployment(
    db: Session,
    pipeline: PipelineExecution,
    repo: Repository,
    environment: str = "production",
) -> DeploymentRecord:
    """Trigger a real deployment hook strictly after all CI stages have succeeded."""
    hook_url, provider, target_url = _resolve_deploy_hook(db, repo)

    # Gate: NEVER deploy if pipeline failed or any non-deploy stage failed
    failed_ci_stages = [
        s for s in pipeline.stages
        if s.key != "deploy" and s.status == "failed"
    ]
    if failed_ci_stages or pipeline.status == "failed":
        reason = "Deployment blocked because one or more CI stages failed."
        record = DeploymentRecord(
            repository_id=repo.id,
            pipeline_id=pipeline.id,
            commit_sha=pipeline.commit_sha,
            commit_message=pipeline.commit_message,
            branch=pipeline.branch,
            environment=environment,
            provider=provider,
            status="blocked",
            deployment_url="",
            message=reason,
        )
        pipeline.deployment_status = "blocked"
        repo.deployment_status = "failed"
        _add_log(db, pipeline.id, "WARN", reason, stage_key="deploy")
        db.add(record)
        db.commit()
        db.refresh(record)
        return record

    # Honest handling when external deploy credentials are not configured
    if not hook_url:
        reason = (
            "Deployment credentials not configured. Set RENDER_DEPLOY_HOOK_URL or "
            "DEPLOY_WEBHOOK_URL in your environment or Settings page to enable automated deployment."
        )
        record = DeploymentRecord(
            repository_id=repo.id,
            pipeline_id=pipeline.id,
            commit_sha=pipeline.commit_sha,
            commit_message=pipeline.commit_message,
            branch=pipeline.branch,
            environment=environment,
            provider=provider,
            status="skipped",
            deployment_url=target_url,
            message=reason,
        )
        pipeline.deployment_status = "skipped"
        _add_log(db, pipeline.id, "WARN", reason, stage_key="deploy")
        db.add(record)
        db.commit()
        db.refresh(record)
        return record

    record = DeploymentRecord(
        repository_id=repo.id,
        pipeline_id=pipeline.id,
        commit_sha=pipeline.commit_sha,
        commit_message=pipeline.commit_message,
        branch=pipeline.branch,
        environment=environment,
        provider=provider,
        status="deploying",
        deployment_url=target_url,
        message=f"Triggering {provider} deployment hook...",
    )
    db.add(record)
    pipeline.deployment_status = "running"
    repo.deployment_status = "deploying"
    _add_log(db, pipeline.id, "INFO", f"Invoking {provider} deployment hook for commit {pipeline.commit_sha[:7]}.", stage_key="deploy")
    db.commit()
    db.refresh(record)

    headers = {"User-Agent": "AutoDeploy-CI-Platform/1.0"}
    if settings.DEPLOY_WEBHOOK_TOKEN and hook_url == settings.DEPLOY_WEBHOOK_URL:
        headers["Authorization"] = f"Bearer {settings.DEPLOY_WEBHOOK_TOKEN}"

    payload = {
        "repository": repo.full_name,
        "branch": pipeline.branch,
        "commit_sha": pipeline.commit_sha,
        "commit_message": pipeline.commit_message,
        "pipeline_id": pipeline.id,
        "environment": environment,
    }

    try:
        async with httpx.AsyncClient(timeout=20.0) as client:
            if "api.render.com/deploy/" in hook_url:
                response = await client.post(hook_url, headers=headers)
            else:
                response = await client.post(hook_url, json=payload, headers=headers)

        if 200 <= response.status_code < 300:
            external_id = ""
            resolved_url = target_url
            try:
                data = response.json()
                if isinstance(data, dict):
                    deploy_obj = data.get("deploy", data)
                    external_id = str(deploy_obj.get("id", ""))
                    resolved_url = deploy_obj.get("url", resolved_url) or resolved_url
            except ValueError:
                pass

            record.status = "success"
            record.external_deploy_id = external_id
            record.deployment_url = resolved_url
            record.deployed_at = _utcnow()
            record.message = f"Deployment triggered successfully via {provider} (HTTP {response.status_code})."
            pipeline.deployment_status = "success"
            repo.deployment_status = "success"
            if resolved_url:
                repo.deploy_url = resolved_url
            _add_log(db, pipeline.id, "SUCCESS", record.message, stage_key="deploy")
        else:
            record.status = "failed"
            record.message = f"Deployment hook returned HTTP {response.status_code}: {response.text[:300]}"
            pipeline.deployment_status = "failed"
            repo.deployment_status = "failed"
            _add_log(db, pipeline.id, "ERROR", record.message, stage_key="deploy")
    except httpx.RequestError as exc:
        record.status = "failed"
        record.message = f"Failed to reach deployment hook: {exc}"
        pipeline.deployment_status = "failed"
        repo.deployment_status = "failed"
        _add_log(db, pipeline.id, "ERROR", record.message, stage_key="deploy")

    db.commit()
    db.refresh(record)
    return record


def get_latest_deployment_url(db: Session, pipeline_id: int) -> str | None:
    rec = (
        db.query(DeploymentRecord)
        .filter(DeploymentRecord.pipeline_id == pipeline_id)
        .order_by(DeploymentRecord.id.desc())
        .first()
    )
    return rec.deployment_url if rec else None
