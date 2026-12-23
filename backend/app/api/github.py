
from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.deps import get_current_user
from app.core.security import decrypt_secret, encrypt_secret, mask_token
from app.models.models import GitHubAccount, User
from app.schemas.schemas import (
    BranchResponse,
    CommitResponse,
    GitHubAccountResponse,
    GitHubConnectRequest,
    RemoteRepoResponse,
)
from app.services.github_service import GitHubAPIError, GitHubService

router = APIRouter(prefix="/github", tags=["GitHub Integration"])


def _get_user_github_service(db: Session, user: User) -> tuple[GitHubAccount, GitHubService]:
    account = db.query(GitHubAccount).filter(GitHubAccount.user_id == user.id).first()
    if not account:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="GitHub account is not connected. Connect your GitHub token in Settings first.",
        )
    token = decrypt_secret(account.encrypted_access_token)
    if not token:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Stored GitHub token is invalid. Please reconnect your GitHub account.",
        )
    return account, GitHubService(access_token=token)


@router.get("/account", response_model=GitHubAccountResponse | None)
def get_account(db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    account = db.query(GitHubAccount).filter(GitHubAccount.user_id == current_user.id).first()
    if not account:
        return None
    return GitHubAccountResponse.model_validate(account)


@router.post("/connect", response_model=GitHubAccountResponse)
async def connect_github(
    payload: GitHubConnectRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    token = payload.access_token.strip()
    service = GitHubService(access_token=token)
    try:
        gh_user = await service.get_authenticated_user()
    except GitHubAPIError as exc:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"GitHub authentication failed: {exc.message}",
        )

    account = db.query(GitHubAccount).filter(GitHubAccount.user_id == current_user.id).first()
    encrypted = encrypt_secret(token)
    preview = mask_token(token)

    if account:
        account.github_user_id = str(gh_user.get("id", ""))
        account.login = gh_user.get("login", "")
        account.avatar_url = gh_user.get("avatar_url", "") or ""
        account.profile_url = gh_user.get("html_url", "") or ""
        account.encrypted_access_token = encrypted
        account.token_preview = preview
    else:
        account = GitHubAccount(
            user_id=current_user.id,
            github_user_id=str(gh_user.get("id", "")),
            login=gh_user.get("login", ""),
            avatar_url=gh_user.get("avatar_url", "") or "",
            profile_url=gh_user.get("html_url", "") or "",
            encrypted_access_token=encrypted,
            token_preview=preview,
        )
        db.add(account)

    db.commit()
    db.refresh(account)
    return GitHubAccountResponse.model_validate(account)


@router.delete("/disconnect", status_code=status.HTTP_204_NO_CONTENT)
def disconnect_github(db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    account = db.query(GitHubAccount).filter(GitHubAccount.user_id == current_user.id).first()
    if account:
        db.delete(account)
        db.commit()


@router.get("/repos", response_model=list[RemoteRepoResponse])
async def list_remote_repos(
    page: int = Query(default=1, ge=1),
    per_page: int = Query(default=50, ge=1, le=100),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    _, service = _get_user_github_service(db, current_user)
    try:
        raw_repos = await service.list_repositories(page=page, per_page=per_page)
    except GitHubAPIError as exc:
        raise HTTPException(status_code=exc.status_code, detail=exc.message)

    return [
        RemoteRepoResponse(
            id=str(r.get("id", "")),
            name=r.get("name", ""),
            full_name=r.get("full_name", ""),
            description=r.get("description") or "",
            html_url=r.get("html_url") or "",
            default_branch=r.get("default_branch") or "main",
            private=bool(r.get("private", False)),
            language=r.get("language") or "",
            updated_at=r.get("updated_at"),
        )
        for r in raw_repos
    ]


@router.get("/repos/{owner}/{repo}/branches", response_model=list[BranchResponse])
async def list_branches(
    owner: str,
    repo: str,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    _, service = _get_user_github_service(db, current_user)
    try:
        raw_branches = await service.list_branches(f"{owner}/{repo}")
    except GitHubAPIError as exc:
        raise HTTPException(status_code=exc.status_code, detail=exc.message)

    return [
        BranchResponse(
            name=b.get("name", ""),
            commit_sha=(b.get("commit") or {}).get("sha", ""),
            protected=bool(b.get("protected", False)),
        )
        for b in raw_branches
    ]


@router.get("/repos/{owner}/{repo}/commits", response_model=list[CommitResponse])
async def list_commits(
    owner: str,
    repo: str,
    branch: str | None = Query(default=None),
    per_page: int = Query(default=15, ge=1, le=50),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    _, service = _get_user_github_service(db, current_user)
    try:
        raw_commits = await service.list_commits(f"{owner}/{repo}", branch=branch, per_page=per_page)
    except GitHubAPIError as exc:
        raise HTTPException(status_code=exc.status_code, detail=exc.message)

    results: list[CommitResponse] = []
    for item in raw_commits:
        commit_obj = item.get("commit") or {}
        author_obj = commit_obj.get("author") or {}
        results.append(
            CommitResponse(
                sha=item.get("sha", ""),
                message=(commit_obj.get("message") or "").splitlines()[0],
                author=author_obj.get("name") or (item.get("author") or {}).get("login") or "unknown",
                date=author_obj.get("date"),
                url=item.get("html_url") or "",
            )
        )
    return results
