from datetime import UTC, datetime, timedelta

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session, joinedload

from app.core.config import settings
from app.core.database import get_db
from app.core.deps import get_current_user
from app.models.models import (
    AppSettings,
    DeploymentRecord,
    GitHubAccount,
    PipelineExecution,
    Repository,
    User,
)
from app.schemas.schemas import (
    ActivityItem,
    DashboardStatsResponse,
    DeploymentTrendPoint,
    PipelineSummaryResponse,
)

router = APIRouter(prefix="/analytics", tags=["Analytics"])


def _pipeline_summary(p: PipelineExecution) -> PipelineSummaryResponse:
    return PipelineSummaryResponse(
        id=p.id,
        repository_id=p.repository_id,
        repository_name=p.repository.full_name if p.repository else "",
        commit_sha=p.commit_sha,
        commit_message=p.commit_message,
        commit_author=p.commit_author,
        branch=p.branch,
        trigger=p.trigger,
        status=p.status,
        deployment_status=p.deployment_status,
        github_run_id=p.github_run_id,
        github_run_url=p.github_run_url,
        duration_seconds=p.duration_seconds,
        started_at=p.started_at,
        finished_at=p.finished_at,
        created_at=p.created_at,
    )


@router.get("/dashboard", response_model=DashboardStatsResponse)
def get_dashboard_stats(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    repos = db.query(Repository).filter(Repository.user_id == current_user.id).all()
    repo_ids = [r.id for r in repos]

    pipelines = []
    deployments = []
    if repo_ids:
        pipelines = (
            db.query(PipelineExecution)
            .options(joinedload(PipelineExecution.repository))
            .filter(PipelineExecution.repository_id.in_(repo_ids))
            .order_by(PipelineExecution.created_at.desc())
            .all()
        )
        deployments = (
            db.query(DeploymentRecord)
            .options(joinedload(DeploymentRecord.repository))
            .filter(DeploymentRecord.repository_id.in_(repo_ids))
            .order_by(DeploymentRecord.created_at.desc())
            .all()
        )

    successful_deployments = sum(1 for d in deployments if d.status == "success")
    failed_deployments = sum(1 for d in deployments if d.status in ("failed", "blocked"))
    running_pipelines = sum(1 for p in pipelines if p.status in ("queued", "running"))

    finished_pipelines = [p for p in pipelines if p.status in ("success", "failed")]
    success_rate = 0.0
    if finished_pipelines:
        success_rate = round(
            (sum(1 for p in finished_pipelines if p.status == "success") / len(finished_pipelines)) * 100,
            1,
        )

    recent_pipelines = [_pipeline_summary(p) for p in pipelines[:8]]
    latest_pipeline = recent_pipelines[0] if recent_pipelines else None

    # Build 7-day trend from real database records
    today = datetime.now(UTC).date()
    day_buckets: dict[str, dict[str, int]] = {}
    for i in range(6, -1, -1):
        d = (today - timedelta(days=i)).isoformat()
        day_buckets[d] = {"success": 0, "failed": 0, "total": 0}

    for p in pipelines:
        day_key = p.created_at.date().isoformat() if p.created_at else today.isoformat()
        if day_key in day_buckets:
            day_buckets[day_key]["total"] += 1
            if p.status == "success":
                day_buckets[day_key]["success"] += 1
            elif p.status == "failed":
                day_buckets[day_key]["failed"] += 1

    trend = [
        DeploymentTrendPoint(
            date=day_key,
            success=counts["success"],
            failed=counts["failed"],
            total=counts["total"],
        )
        for day_key, counts in day_buckets.items()
    ]

    # Recent activity feed combining pipelines & deployments
    activity: list[ActivityItem] = []
    for p in pipelines[:6]:
        activity.append(
            ActivityItem(
                id=f"pipeline-{p.id}",
                type="pipeline",
                title=f"Pipeline #{p.id} on {p.repository.name if p.repository else 'repo'}",
                subtitle=f"{p.branch} · {p.commit_sha[:7]} · {p.commit_message[:50]}",
                status=p.status,
                timestamp=p.created_at,
                link=f"/pipelines/{p.id}",
            )
        )
    for d in deployments[:4]:
        activity.append(
            ActivityItem(
                id=f"deploy-{d.id}",
                type="deployment",
                title=f"Deployment #{d.id} ({d.provider})",
                subtitle=f"{d.repository.name if d.repository else 'repo'} · {d.commit_sha[:7]}",
                status=d.status,
                timestamp=d.created_at,
                link="/deployments",
            )
        )
    activity.sort(key=lambda item: item.timestamp, reverse=True)
    activity = activity[:8]

    gh_account = db.query(GitHubAccount).filter(GitHubAccount.user_id == current_user.id).first()
    user_settings = db.query(AppSettings).filter(AppSettings.user_id == current_user.id).first()
    deploy_configured = bool(
        settings.deployment_configured
        or (user_settings and user_settings.encrypted_deploy_hook_url)
    )
    webhook_configured = bool(
        settings.webhook_secret_configured
        or (user_settings and user_settings.encrypted_webhook_secret)
    )

    return DashboardStatsResponse(
        total_repositories=len(repos),
        total_pipelines=len(pipelines),
        successful_deployments=successful_deployments,
        failed_deployments=failed_deployments,
        running_pipelines=running_pipelines,
        success_rate=success_rate,
        latest_pipeline=latest_pipeline,
        recent_pipelines=recent_pipelines,
        recent_activity=activity,
        deployment_trend=trend,
        integration_status={
            "github_connected": bool(gh_account),
            "github_login": gh_account.login if gh_account else "",
            "deployment_configured": deploy_configured,
            "webhook_secret_configured": webhook_configured,
        },
    )
