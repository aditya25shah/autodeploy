
from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.orm import Session, joinedload

from app.core.database import get_db
from app.core.deps import get_current_user
from app.models.models import DeploymentRecord, PipelineExecution, Repository, User
from app.schemas.schemas import DeploymentResponse
from app.services.deployment_service import execute_deployment

router = APIRouter(prefix="/deployments", tags=["Deployments"])


def _to_response(d: DeploymentRecord) -> DeploymentResponse:
    return DeploymentResponse(
        id=d.id,
        repository_id=d.repository_id,
        repository_name=d.repository.full_name if d.repository else "",
        pipeline_id=d.pipeline_id,
        commit_sha=d.commit_sha,
        commit_message=d.commit_message,
        branch=d.branch,
        environment=d.environment,
        provider=d.provider,
        status=d.status,
        deployment_url=d.deployment_url,
        external_deploy_id=d.external_deploy_id,
        message=d.message,
        deployed_at=d.deployed_at,
        created_at=d.created_at,
    )


@router.get("", response_model=list[DeploymentResponse])
def list_deployments(
    repository_id: int | None = Query(default=None),
    status_filter: str | None = Query(default=None, alias="status"),
    limit: int = Query(default=50, ge=1, le=200),
    offset: int = Query(default=0, ge=0),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    query = (
        db.query(DeploymentRecord)
        .join(Repository, DeploymentRecord.repository_id == Repository.id)
        .options(joinedload(DeploymentRecord.repository))
        .filter(Repository.user_id == current_user.id)
    )
    if repository_id is not None:
        query = query.filter(DeploymentRecord.repository_id == repository_id)
    if status_filter:
        query = query.filter(DeploymentRecord.status == status_filter)

    rows = (
        query.order_by(DeploymentRecord.created_at.desc())
        .offset(offset)
        .limit(limit)
        .all()
    )
    return [_to_response(r) for r in rows]


@router.get("/{deployment_id}", response_model=DeploymentResponse)
def get_deployment(
    deployment_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    record = (
        db.query(DeploymentRecord)
        .join(Repository, DeploymentRecord.repository_id == Repository.id)
        .options(joinedload(DeploymentRecord.repository))
        .filter(DeploymentRecord.id == deployment_id, Repository.user_id == current_user.id)
        .first()
    )
    if not record:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Deployment not found.")
    return _to_response(record)


@router.post("/from-pipeline/{pipeline_id}", response_model=DeploymentResponse, status_code=status.HTTP_201_CREATED)
async def trigger_deployment_for_pipeline(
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

    record = await execute_deployment(db, pipeline, pipeline.repository)
    db.refresh(record)
    return _to_response(record)
