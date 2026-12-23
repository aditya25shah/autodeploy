
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.core.config import settings
from app.core.database import get_db
from app.core.deps import get_current_user
from app.core.security import decrypt_secret, encrypt_secret
from app.models.models import AppSettings, GitHubAccount, Repository, User
from app.schemas.schemas import (
    PipelineDetailResponse,
    PipelineStageResponse,
    RepositoryConnectRequest,
    RepositoryResponse,
    RepositoryUpdateRequest,
    TriggerPipelineRequest,
)
from app.services.github_service import GitHubAPIError, GitHubService
from app.services.pipeline_service import (
    create_pipeline_execution,
    dispatch_to_github_actions,
)

router = APIRouter(prefix="/repositories", tags=["Repositories"])


def _to_repo_response(repo: Repository) -> RepositoryResponse:
    return RepositoryResponse(
        id=repo.id,
        github_repo_id=repo.github_repo_id,
        name=repo.name,
        full_name=repo.full_name,
        description=repo.description,
        html_url=repo.html_url,
        default_branch=repo.default_branch,
        deploy_branch=repo.deploy_branch,
        workflow_file=repo.workflow_file,
        is_private=repo.is_private,
        language=repo.language,
        webhook_id=repo.webhook_id,
        webhook_active=repo.webhook_active,
        auto_deploy=repo.auto_deploy,
        last_commit_sha=repo.last_commit_sha,
        last_commit_message=repo.last_commit_message,
        last_commit_author=repo.last_commit_author,
        deployment_status=repo.deployment_status,
        deploy_url=repo.deploy_url,
        has_deploy_hook=bool(repo.deploy_hook_url_encrypted),
        created_at=repo.created_at,
        updated_at=repo.updated_at,
    )


def _get_webhook_secret(db: Session, user_id: int) -> str:
    user_settings = db.query(AppSettings).filter(AppSettings.user_id == user_id).first()
    if user_settings and user_settings.encrypted_webhook_secret:
        secret = decrypt_secret(user_settings.encrypted_webhook_secret)
        if secret:
            return secret
    return settings.GITHUB_WEBHOOK_SECRET


@router.get("", response_model=list[RepositoryResponse])
def list_repositories(db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    repos = (
        db.query(Repository)
        .filter(Repository.user_id == current_user.id)
        .order_by(Repository.updated_at.desc())
        .all()
    )
    return [_to_repo_response(r) for r in repos]


@router.post("", response_model=RepositoryResponse, status_code=status.HTTP_201_CREATED)
async def connect_repository(
    payload: RepositoryConnectRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    full_name = payload.full_name.strip().strip("/")
    if "/" not in full_name or len(full_name.split("/")) != 2:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Repository full_name must be in 'owner/repo' format.",
        )

    existing = (
        db.query(Repository)
        .filter(Repository.user_id == current_user.id, Repository.full_name == full_name)
        .first()
    )
    if existing:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=f"Repository '{full_name}' is already connected.",
        )

    owner, repo_name = full_name.split("/", 1)
    repo_meta = {
        "id": None,
        "name": repo_name,
        "description": "",
        "html_url": f"https://github.com/{full_name}",
        "default_branch": payload.deploy_branch or "main",
        "private": False,
        "language": "",
    }
    last_sha = ""
    last_msg = ""
    last_author = ""

    gh_account = db.query(GitHubAccount).filter(GitHubAccount.user_id == current_user.id).first()
    gh_service = None
    if gh_account:
        token = decrypt_secret(gh_account.encrypted_access_token)
        if token:
            gh_service = GitHubService(access_token=token)
            try:
                fetched = await gh_service.get_repository(full_name)
                repo_meta = {
                    "id": str(fetched.get("id", "")),
                    "name": fetched.get("name", repo_name),
                    "description": fetched.get("description") or "",
                    "html_url": fetched.get("html_url") or f"https://github.com/{full_name}",
                    "default_branch": fetched.get("default_branch") or "main",
                    "private": bool(fetched.get("private", False)),
                    "language": fetched.get("language") or "",
                }
                commits = await gh_service.list_commits(
                    full_name,
                    branch=payload.deploy_branch or repo_meta["default_branch"],
                    per_page=1,
                )
                if commits:
                    c = commits[0]
                    c_obj = c.get("commit") or {}
                    a_obj = c_obj.get("author") or {}
                    last_sha = c.get("sha", "")
                    last_msg = (c_obj.get("message") or "").splitlines()[0]
                    last_author = a_obj.get("name") or (c.get("author") or {}).get("login") or ""
            except GitHubAPIError:
                # Allow connecting repository record even if remote lookup fails
                pass

    repo = Repository(
        user_id=current_user.id,
        github_repo_id=repo_meta["id"],
        name=repo_meta["name"],
        full_name=full_name,
        description=repo_meta["description"],
        html_url=repo_meta["html_url"],
        default_branch=repo_meta["default_branch"],
        deploy_branch=payload.deploy_branch or repo_meta["default_branch"],
        workflow_file=payload.workflow_file or settings.GITHUB_DEFAULT_WORKFLOW,
        is_private=repo_meta["private"],
        language=repo_meta["language"],
        auto_deploy=payload.auto_deploy,
        last_commit_sha=last_sha,
        last_commit_message=last_msg,
        last_commit_author=last_author,
        deploy_url=payload.deploy_url.strip(),
        deploy_hook_url_encrypted=encrypt_secret(payload.deploy_hook_url.strip()) if payload.deploy_hook_url.strip() else "",
    )

    if payload.register_webhook and gh_service:
        secret = _get_webhook_secret(db, current_user.id)
        if secret and settings.PUBLIC_BASE_URL.startswith("http"):
            callback_url = f"{settings.PUBLIC_BASE_URL.rstrip('/')}{settings.API_V1_PREFIX}/webhooks/github"
            try:
                hook = await gh_service.register_webhook(full_name, callback_url, secret)
                repo.webhook_id = str(hook.get("id", ""))
                repo.webhook_active = bool(hook.get("active", True))
            except GitHubAPIError:
                repo.webhook_active = False

    db.add(repo)
    db.commit()
    db.refresh(repo)
    return _to_repo_response(repo)


@router.get("/{repo_id}", response_model=RepositoryResponse)
def get_repository(
    repo_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    repo = db.query(Repository).filter(Repository.id == repo_id, Repository.user_id == current_user.id).first()
    if not repo:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Repository not found.")
    return _to_repo_response(repo)


@router.patch("/{repo_id}", response_model=RepositoryResponse)
def update_repository(
    repo_id: int,
    payload: RepositoryUpdateRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    repo = db.query(Repository).filter(Repository.id == repo_id, Repository.user_id == current_user.id).first()
    if not repo:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Repository not found.")

    if payload.deploy_branch is not None:
        repo.deploy_branch = payload.deploy_branch
    if payload.workflow_file is not None:
        repo.workflow_file = payload.workflow_file
    if payload.auto_deploy is not None:
        repo.auto_deploy = payload.auto_deploy
    if payload.deploy_url is not None:
        repo.deploy_url = payload.deploy_url.strip()
    if payload.deploy_hook_url is not None:
        repo.deploy_hook_url_encrypted = (
            encrypt_secret(payload.deploy_hook_url.strip()) if payload.deploy_hook_url.strip() else ""
        )

    db.commit()
    db.refresh(repo)
    return _to_repo_response(repo)


@router.delete("/{repo_id}", status_code=status.HTTP_204_NO_CONTENT)
async def disconnect_repository(
    repo_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    repo = db.query(Repository).filter(Repository.id == repo_id, Repository.user_id == current_user.id).first()
    if not repo:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Repository not found.")

    if repo.webhook_id:
        gh_account = db.query(GitHubAccount).filter(GitHubAccount.user_id == current_user.id).first()
        if gh_account:
            token = decrypt_secret(gh_account.encrypted_access_token)
            if token:
                try:
                    await GitHubService(access_token=token).delete_webhook(repo.full_name, repo.webhook_id)
                except GitHubAPIError:
                    pass

    db.delete(repo)
    db.commit()


@router.post("/{repo_id}/webhook", response_model=RepositoryResponse)
async def register_repo_webhook(
    repo_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    repo = db.query(Repository).filter(Repository.id == repo_id, Repository.user_id == current_user.id).first()
    if not repo:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Repository not found.")

    gh_account = db.query(GitHubAccount).filter(GitHubAccount.user_id == current_user.id).first()
    if not gh_account:
        raise HTTPException(status_code=400, detail="Connect your GitHub account in Settings first.")

    secret = _get_webhook_secret(db, current_user.id)
    if not secret:
        raise HTTPException(
            status_code=400,
            detail="Webhook secret not configured. Set GITHUB_WEBHOOK_SECRET or save one in Settings.",
        )

    token = decrypt_secret(gh_account.encrypted_access_token)
    callback_url = f"{settings.PUBLIC_BASE_URL.rstrip('/')}{settings.API_V1_PREFIX}/webhooks/github"
    try:
        hook = await GitHubService(access_token=token).register_webhook(repo.full_name, callback_url, secret)
    except GitHubAPIError as exc:
        raise HTTPException(status_code=exc.status_code, detail=f"Webhook registration failed: {exc.message}")

    repo.webhook_id = str(hook.get("id", ""))
    repo.webhook_active = True
    db.commit()
    db.refresh(repo)
    return _to_repo_response(repo)


@router.post("/{repo_id}/trigger", response_model=PipelineDetailResponse, status_code=status.HTTP_201_CREATED)
async def trigger_pipeline(
    repo_id: int,
    payload: TriggerPipelineRequest = TriggerPipelineRequest(),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    repo = db.query(Repository).filter(Repository.id == repo_id, Repository.user_id == current_user.id).first()
    if not repo:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Repository not found.")

    branch = payload.branch or repo.deploy_branch or repo.default_branch
    commit_sha = payload.commit_sha or repo.last_commit_sha or "manual-trigger"
    commit_msg = payload.commit_message or f"Manual build triggered by {current_user.username}"

    execution = create_pipeline_execution(
        db=db,
        repo=repo,
        commit_sha=commit_sha,
        commit_message=commit_msg,
        commit_author=current_user.username,
        branch=branch,
        trigger="manual",
    )

    if payload.dispatch_github_actions:
        await dispatch_to_github_actions(db, execution, repo)

    db.refresh(execution)
    return PipelineDetailResponse(
        id=execution.id,
        repository_id=execution.repository_id,
        repository_name=repo.full_name,
        commit_sha=execution.commit_sha,
        commit_message=execution.commit_message,
        commit_author=execution.commit_author,
        branch=execution.branch,
        trigger=execution.trigger,
        status=execution.status,
        deployment_status=execution.deployment_status,
        github_run_id=execution.github_run_id,
        github_run_url=execution.github_run_url,
        duration_seconds=execution.duration_seconds,
        started_at=execution.started_at,
        finished_at=execution.finished_at,
        created_at=execution.created_at,
        stages=[PipelineStageResponse.model_validate(s) for s in execution.stages],
        deployment_url=repo.deploy_url,
    )
