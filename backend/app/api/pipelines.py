
from fastapi import APIRouter, Depends, Header, HTTPException, Query, Request, status
from sqlalchemy.orm import Session, joinedload

from app.core.config import settings
from app.core.database import get_db
from app.core.deps import get_current_user
from app.core.security import decrypt_secret, verify_github_signature
from app.models.models import (
    AppSettings,
    PipelineExecution,
    Repository,
    User,
)
from app.schemas.schemas import (
    PipelineCallbackRequest,
    PipelineDetailResponse,
    PipelineLogResponse,
    PipelineStageResponse,
    PipelineSummaryResponse,
)
from app.services.deployment_service import get_latest_deployment_url
from app.services.pipeline_service import (
    apply_stage_update,
    create_pipeline_execution,
    dispatch_to_github_actions,
)

router = APIRouter(prefix="/pipelines", tags=["Pipelines"])


def _to_summary(p: PipelineExecution) -> PipelineSummaryResponse:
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


def _to_detail(db: Session, p: PipelineExecution) -> PipelineDetailResponse:
    summary = _to_summary(p)
    dep_url = get_latest_deployment_url(db, p.id) or (p.repository.deploy_url if p.repository else "")
    return PipelineDetailResponse(
        **summary.model_dump(),
        stages=[PipelineStageResponse.model_validate(s) for s in p.stages],
        deployment_url=dep_url or "",
    )


@router.get("", response_model=list[PipelineSummaryResponse])
def list_pipelines(
    repository_id: int | None = Query(default=None),
    status_filter: str | None = Query(default=None, alias="status"),
    limit: int = Query(default=50, ge=1, le=200),
    offset: int = Query(default=0, ge=0),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    query = (
        db.query(PipelineExecution)
        .join(Repository, PipelineExecution.repository_id == Repository.id)
        .options(joinedload(PipelineExecution.repository))
        .filter(Repository.user_id == current_user.id)
    )
    if repository_id is not None:
        query = query.filter(PipelineExecution.repository_id == repository_id)
    if status_filter:
        query = query.filter(PipelineExecution.status == status_filter)

    rows = (
        query.order_by(PipelineExecution.created_at.desc())
        .offset(offset)
        .limit(limit)
        .all()
    )
    return [_to_summary(r) for r in rows]


@router.post("/callback", response_model=PipelineDetailResponse)
async def pipeline_callback(
    request: Request,
    payload: PipelineCallbackRequest,
    x_autodeploy_signature: str | None = Header(default=None),
    db: Session = Depends(get_db),
):
    """HMAC-authenticated callback used by GitHub Actions runners to report live stage updates."""
    raw_body = await request.body()

    pipeline = (
        db.query(PipelineExecution)
        .options(joinedload(PipelineExecution.repository), joinedload(PipelineExecution.stages))
        .filter(PipelineExecution.id == payload.pipeline_id)
        .first()
    )
    if not pipeline:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Pipeline execution not found.")

    user_settings = db.query(AppSettings).filter(AppSettings.user_id == pipeline.repository.user_id).first()
    secret = ""
    if user_settings and user_settings.encrypted_webhook_secret:
        secret = decrypt_secret(user_settings.encrypted_webhook_secret)
    if not secret:
        secret = settings.GITHUB_WEBHOOK_SECRET

    if not secret:
        raise HTTPException(status_code=503, detail="Webhook secret not configured.")

    if not verify_github_signature(raw_body, x_autodeploy_signature, secret):
        raise HTTPException(status_code=401, detail="Invalid callback signature.")

    updated = await apply_stage_update(
        db=db,
        pipeline=pipeline,
        stage_key=payload.stage_key,
        stage_status=payload.stage_status,
        summary=payload.summary,
        log_level=payload.log_level,
        log_message=payload.log_message,
        duration_seconds=payload.duration_seconds,
        github_run_id=payload.github_run_id,
        github_run_url=payload.github_run_url,
        finish_pipeline=payload.finish_pipeline,
        trigger_deploy=payload.trigger_deploy,
    )
    return _to_detail(db, updated)


@router.get("/{pipeline_id}", response_model=PipelineDetailResponse)
def get_pipeline(
    pipeline_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    pipeline = (
        db.query(PipelineExecution)
        .join(Repository, PipelineExecution.repository_id == Repository.id)
        .options(joinedload(PipelineExecution.repository), joinedload(PipelineExecution.stages))
        .filter(PipelineExecution.id == pipeline_id, Repository.user_id == current_user.id)
        .first()
    )
    if not pipeline:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Pipeline execution not found.")
    return _to_detail(db, pipeline)


@router.get("/{pipeline_id}/logs", response_model=list[PipelineLogResponse])
def get_pipeline_logs(
    pipeline_id: int,
    level: str | None = Query(default=None),
    stage_key: str | None = Query(default=None),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    pipeline = (
        db.query(PipelineExecution)
        .join(Repository, PipelineExecution.repository_id == Repository.id)
        .options(joinedload(PipelineExecution.repository), joinedload(PipelineExecution.logs))
        .filter(PipelineExecution.id == pipeline_id, Repository.user_id == current_user.id)
        .first()
    )
    if not pipeline:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Pipeline execution not found.")

    logs = pipeline.logs
    if level:
        logs = [l for l in logs if l.level.upper() == level.upper()]
    if stage_key:
        logs = [l for l in logs if l.stage_key == stage_key]

    return [
        PipelineLogResponse(
            id=l.id,
            pipeline_id=l.pipeline_id,
            stage_key=l.stage_key,
            level=l.level,
            message=l.message,
            timestamp=l.timestamp,
            repository_name=pipeline.repository.full_name,
        )
        for l in logs
    ]


@router.post("/{pipeline_id}/retry", response_model=PipelineDetailResponse, status_code=status.HTTP_201_CREATED)
async def retry_pipeline(
    pipeline_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    original = (
        db.query(PipelineExecution)
        .join(Repository, PipelineExecution.repository_id == Repository.id)
        .options(joinedload(PipelineExecution.repository))
        .filter(PipelineExecution.id == pipeline_id, Repository.user_id == current_user.id)
        .first()
    )
    if not original:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Pipeline execution not found.")

    repo = original.repository
    new_exec = create_pipeline_execution(
        db=db,
        repo=repo,
        commit_sha=original.commit_sha,
        commit_message=original.commit_message,
        commit_author=current_user.username,
        branch=original.branch,
        trigger="retry",
    )
    await dispatch_to_github_actions(db, new_exec, repo)
    db.refresh(new_exec)
    return _to_detail(db, new_exec)
