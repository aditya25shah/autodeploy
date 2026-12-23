
from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.deps import get_current_user
from app.models.models import PipelineExecution, PipelineLog, Repository, User
from app.schemas.schemas import PipelineLogResponse

router = APIRouter(prefix="/logs", tags=["Logs"])


@router.get("", response_model=list[PipelineLogResponse])
def query_logs(
    pipeline_id: int | None = Query(default=None),
    repository_id: int | None = Query(default=None),
    level: str | None = Query(default=None),
    stage_key: str | None = Query(default=None),
    search: str | None = Query(default=None),
    limit: int = Query(default=200, ge=1, le=1000),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    query = (
        db.query(PipelineLog, Repository.full_name)
        .join(PipelineExecution, PipelineLog.pipeline_id == PipelineExecution.id)
        .join(Repository, PipelineExecution.repository_id == Repository.id)
        .filter(Repository.user_id == current_user.id)
    )
    if pipeline_id is not None:
        query = query.filter(PipelineLog.pipeline_id == pipeline_id)
    if repository_id is not None:
        query = query.filter(Repository.id == repository_id)
    if level:
        query = query.filter(PipelineLog.level == level.upper())
    if stage_key:
        query = query.filter(PipelineLog.stage_key == stage_key)
    if search:
        pattern = f"%{search.strip()}%"
        query = query.filter(PipelineLog.message.ilike(pattern))

    rows = query.order_by(PipelineLog.id.desc()).limit(limit).all()
    rows.reverse()

    return [
        PipelineLogResponse(
            id=log.id,
            pipeline_id=log.pipeline_id,
            stage_key=log.stage_key,
            level=log.level,
            message=log.message,
            timestamp=log.timestamp,
            repository_name=repo_name,
        )
        for log, repo_name in rows
    ]
