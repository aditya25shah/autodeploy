from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.core.config import settings
from app.core.database import get_db
from app.core.deps import get_current_user
from app.core.security import encrypt_secret
from app.models.models import AppSettings, GitHubAccount, User
from app.schemas.schemas import AppSettingsResponse, AppSettingsUpdateRequest

router = APIRouter(prefix="/settings", tags=["Settings"])

REQUIRED_ENV_VARS = [
    {
        "key": "GITHUB_WEBHOOK_SECRET",
        "purpose": "Verifies HMAC-SHA256 signatures on incoming GitHub push webhooks and Actions callbacks.",
        "required": True,
    },
    {
        "key": "RENDER_DEPLOY_HOOK_URL",
        "purpose": "Enables real automated deployments to Render after CI passes.",
        "required": False,
    },
    {
        "key": "DEPLOY_WEBHOOK_URL",
        "purpose": "Alternative generic deployment webhook endpoint (Railway, Fly, custom Docker host).",
        "required": False,
    },
    {
        "key": "PUBLIC_BASE_URL",
        "purpose": "Public URL of this AutoDeploy backend for registering GitHub webhooks.",
        "required": True,
    },
    {
        "key": "DATABASE_URL",
        "purpose": "Defaults to SQLite locally; set a PostgreSQL connection string in production.",
        "required": False,
    },
]


def _get_or_create_settings(db: Session, user_id: int) -> AppSettings:
    record = db.query(AppSettings).filter(AppSettings.user_id == user_id).first()
    if not record:
        record = AppSettings(user_id=user_id, deploy_provider=settings.DEPLOY_PROVIDER or "render")
        db.add(record)
        db.commit()
        db.refresh(record)
    return record


def _build_response(db: Session, user: User, record: AppSettings) -> AppSettingsResponse:
    gh = db.query(GitHubAccount).filter(GitHubAccount.user_id == user.id).first()
    env_items = []
    for item in REQUIRED_ENV_VARS:
        configured = False
        if item["key"] == "GITHUB_WEBHOOK_SECRET":
            configured = bool(settings.GITHUB_WEBHOOK_SECRET or record.encrypted_webhook_secret)
        elif item["key"] == "RENDER_DEPLOY_HOOK_URL":
            configured = bool(settings.RENDER_DEPLOY_HOOK_URL)
        elif item["key"] == "DEPLOY_WEBHOOK_URL":
            configured = bool(settings.DEPLOY_WEBHOOK_URL or record.encrypted_deploy_hook_url)
        elif item["key"] == "PUBLIC_BASE_URL":
            configured = bool(settings.PUBLIC_BASE_URL)
        elif item["key"] == "DATABASE_URL":
            configured = bool(settings.DATABASE_URL)
        env_items.append({**item, "configured": configured})

    return AppSettingsResponse(
        deploy_provider=record.deploy_provider,
        default_deploy_url=record.default_deploy_url,
        has_deploy_hook=bool(record.encrypted_deploy_hook_url or settings.deployment_configured),
        has_webhook_secret=bool(record.encrypted_webhook_secret or settings.webhook_secret_configured),
        auto_deploy_enabled=record.auto_deploy_enabled,
        notify_on_failure=record.notify_on_failure,
        notify_on_success=record.notify_on_success,
        webhook_endpoint=f"{settings.PUBLIC_BASE_URL.rstrip('/')}{settings.API_V1_PREFIX}/webhooks/github",
        github_connected=bool(gh),
        github_login=gh.login if gh else "",
        server_deployment_configured=settings.deployment_configured,
        server_webhook_secret_configured=settings.webhook_secret_configured,
        required_env_vars=env_items,
        updated_at=record.updated_at,
    )


@router.get("", response_model=AppSettingsResponse)
def get_settings_endpoint(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    record = _get_or_create_settings(db, current_user.id)
    return _build_response(db, current_user, record)


@router.patch("", response_model=AppSettingsResponse)
def update_settings_endpoint(
    payload: AppSettingsUpdateRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    record = _get_or_create_settings(db, current_user.id)

    if payload.deploy_provider is not None:
        record.deploy_provider = payload.deploy_provider.strip()
    if payload.default_deploy_url is not None:
        record.default_deploy_url = payload.default_deploy_url.strip()
    if payload.deploy_hook_url is not None:
        val = payload.deploy_hook_url.strip()
        record.encrypted_deploy_hook_url = encrypt_secret(val) if val else ""
    if payload.webhook_secret is not None:
        val = payload.webhook_secret.strip()
        record.encrypted_webhook_secret = encrypt_secret(val) if val else ""
    if payload.auto_deploy_enabled is not None:
        record.auto_deploy_enabled = payload.auto_deploy_enabled
    if payload.notify_on_failure is not None:
        record.notify_on_failure = payload.notify_on_failure
    if payload.notify_on_success is not None:
        record.notify_on_success = payload.notify_on_success

    db.commit()
    db.refresh(record)
    return _build_response(db, current_user, record)
