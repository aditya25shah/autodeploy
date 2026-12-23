from datetime import UTC, datetime

from sqlalchemy import (
    Boolean,
    DateTime,
    Float,
    ForeignKey,
    Index,
    Integer,
    String,
    Text,
    UniqueConstraint,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.database import Base


def utcnow() -> datetime:
    return datetime.now(UTC)


class User(Base):
    __tablename__ = "users"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    email: Mapped[str] = mapped_column(String(255), unique=True, index=True, nullable=False)
    username: Mapped[str] = mapped_column(String(100), unique=True, index=True, nullable=False)
    full_name: Mapped[str] = mapped_column(String(150), default="", nullable=False)
    hashed_password: Mapped[str] = mapped_column(String(255), nullable=False)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, nullable=False)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, onupdate=utcnow, nullable=False)

    github_account: Mapped["GitHubAccount | None"] = relationship(
        back_populates="user", uselist=False, cascade="all, delete-orphan"
    )
    repositories: Mapped[list["Repository"]] = relationship(
        back_populates="user", cascade="all, delete-orphan"
    )
    settings: Mapped["AppSettings | None"] = relationship(
        back_populates="user", uselist=False, cascade="all, delete-orphan"
    )


class GitHubAccount(Base):
    __tablename__ = "github_accounts"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), unique=True, nullable=False)
    github_user_id: Mapped[str] = mapped_column(String(100), index=True, nullable=False)
    login: Mapped[str] = mapped_column(String(100), nullable=False)
    avatar_url: Mapped[str] = mapped_column(String(500), default="", nullable=False)
    profile_url: Mapped[str] = mapped_column(String(500), default="", nullable=False)
    # Encrypted with Fernet; never returned in API responses
    encrypted_access_token: Mapped[str] = mapped_column(Text, nullable=False)
    token_preview: Mapped[str] = mapped_column(String(32), default="", nullable=False)
    connected_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, nullable=False)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, onupdate=utcnow, nullable=False)

    user: Mapped["User"] = relationship(back_populates="github_account")


class Repository(Base):
    __tablename__ = "repositories"
    __table_args__ = (
        UniqueConstraint("user_id", "full_name", name="uq_user_repo_full_name"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), index=True, nullable=False)
    github_repo_id: Mapped[str | None] = mapped_column(String(100), nullable=True)
    name: Mapped[str] = mapped_column(String(150), nullable=False)
    full_name: Mapped[str] = mapped_column(String(300), index=True, nullable=False)
    description: Mapped[str] = mapped_column(Text, default="", nullable=False)
    html_url: Mapped[str] = mapped_column(String(500), default="", nullable=False)
    default_branch: Mapped[str] = mapped_column(String(150), default="main", nullable=False)
    deploy_branch: Mapped[str] = mapped_column(String(150), default="main", nullable=False)
    workflow_file: Mapped[str] = mapped_column(String(200), default="autodeploy-ci.yml", nullable=False)
    is_private: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    language: Mapped[str] = mapped_column(String(80), default="", nullable=False)

    # Webhook info
    webhook_id: Mapped[str | None] = mapped_column(String(100), nullable=True)
    webhook_active: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    auto_deploy: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)

    # Latest commit & status snapshot
    last_commit_sha: Mapped[str] = mapped_column(String(64), default="", nullable=False)
    last_commit_message: Mapped[str] = mapped_column(Text, default="", nullable=False)
    last_commit_author: Mapped[str] = mapped_column(String(150), default="", nullable=False)
    deployment_status: Mapped[str] = mapped_column(String(40), default="idle", index=True, nullable=False)
    deploy_url: Mapped[str] = mapped_column(String(500), default="", nullable=False)
    deploy_hook_url_encrypted: Mapped[str] = mapped_column(Text, default="", nullable=False)

    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, nullable=False)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, onupdate=utcnow, nullable=False)

    user: Mapped["User"] = relationship(back_populates="repositories")
    pipelines: Mapped[list["PipelineExecution"]] = relationship(
        back_populates="repository", cascade="all, delete-orphan", order_by="desc(PipelineExecution.created_at)"
    )
    deployments: Mapped[list["DeploymentRecord"]] = relationship(
        back_populates="repository", cascade="all, delete-orphan", order_by="desc(DeploymentRecord.created_at)"
    )


class PipelineExecution(Base):
    __tablename__ = "pipeline_executions"
    __table_args__ = (
        Index("ix_pipeline_repo_created", "repository_id", "created_at"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    repository_id: Mapped[int] = mapped_column(ForeignKey("repositories.id", ondelete="CASCADE"), index=True, nullable=False)
    commit_sha: Mapped[str] = mapped_column(String(64), index=True, nullable=False)
    commit_message: Mapped[str] = mapped_column(Text, default="", nullable=False)
    commit_author: Mapped[str] = mapped_column(String(150), default="", nullable=False)
    branch: Mapped[str] = mapped_column(String(150), nullable=False)
    trigger: Mapped[str] = mapped_column(String(50), default="push", nullable=False)  # push | manual | webhook | retry
    status: Mapped[str] = mapped_column(String(40), default="queued", index=True, nullable=False)  # queued | running | success | failed | cancelled
    deployment_status: Mapped[str] = mapped_column(String(40), default="pending", nullable=False)  # pending | running | success | failed | blocked | skipped

    # GitHub Actions metadata
    github_run_id: Mapped[str | None] = mapped_column(String(100), nullable=True)
    github_run_url: Mapped[str] = mapped_column(String(500), default="", nullable=False)

    duration_seconds: Mapped[float | None] = mapped_column(Float, nullable=True)
    started_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    finished_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, nullable=False)

    repository: Mapped["Repository"] = relationship(back_populates="pipelines")
    stages: Mapped[list["PipelineStage"]] = relationship(
        back_populates="pipeline", cascade="all, delete-orphan", order_by="PipelineStage.order_index"
    )
    logs: Mapped[list["PipelineLog"]] = relationship(
        back_populates="pipeline", cascade="all, delete-orphan", order_by="PipelineLog.id"
    )
    deployment: Mapped["DeploymentRecord | None"] = relationship(
        back_populates="pipeline", uselist=False, cascade="all, delete-orphan"
    )


class PipelineStage(Base):
    __tablename__ = "pipeline_stages"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    pipeline_id: Mapped[int] = mapped_column(ForeignKey("pipeline_executions.id", ondelete="CASCADE"), index=True, nullable=False)
    order_index: Mapped[int] = mapped_column(Integer, nullable=False)
    name: Mapped[str] = mapped_column(String(120), nullable=False)
    key: Mapped[str] = mapped_column(String(60), nullable=False)
    status: Mapped[str] = mapped_column(String(40), default="pending", nullable=False)  # pending | running | success | failed | skipped | blocked
    summary: Mapped[str] = mapped_column(Text, default="", nullable=False)
    duration_seconds: Mapped[float | None] = mapped_column(Float, nullable=True)
    started_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    finished_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)

    pipeline: Mapped["PipelineExecution"] = relationship(back_populates="stages")


class DeploymentRecord(Base):
    __tablename__ = "deployment_records"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    repository_id: Mapped[int] = mapped_column(ForeignKey("repositories.id", ondelete="CASCADE"), index=True, nullable=False)
    pipeline_id: Mapped[int | None] = mapped_column(ForeignKey("pipeline_executions.id", ondelete="SET NULL"), nullable=True, index=True)
    commit_sha: Mapped[str] = mapped_column(String(64), nullable=False)
    commit_message: Mapped[str] = mapped_column(Text, default="", nullable=False)
    branch: Mapped[str] = mapped_column(String(150), nullable=False)
    environment: Mapped[str] = mapped_column(String(60), default="production", nullable=False)
    provider: Mapped[str] = mapped_column(String(60), default="render", nullable=False)
    status: Mapped[str] = mapped_column(String(40), default="pending", index=True, nullable=False)  # pending | deploying | success | failed | blocked | skipped
    deployment_url: Mapped[str] = mapped_column(String(500), default="", nullable=False)
    external_deploy_id: Mapped[str] = mapped_column(String(150), default="", nullable=False)
    message: Mapped[str] = mapped_column(Text, default="", nullable=False)
    deployed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, nullable=False)

    repository: Mapped["Repository"] = relationship(back_populates="deployments")
    pipeline: Mapped["PipelineExecution | None"] = relationship(back_populates="deployment")


class PipelineLog(Base):
    __tablename__ = "pipeline_logs"
    __table_args__ = (
        Index("ix_logs_pipeline_level", "pipeline_id", "level"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    pipeline_id: Mapped[int] = mapped_column(ForeignKey("pipeline_executions.id", ondelete="CASCADE"), index=True, nullable=False)
    stage_key: Mapped[str] = mapped_column(String(60), default="system", index=True, nullable=False)
    level: Mapped[str] = mapped_column(String(20), default="INFO", index=True, nullable=False)  # INFO | WARN | ERROR | SUCCESS | DEBUG
    message: Mapped[str] = mapped_column(Text, nullable=False)
    timestamp: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, index=True, nullable=False)

    pipeline: Mapped["PipelineExecution"] = relationship(back_populates="logs")


class AppSettings(Base):
    __tablename__ = "app_settings"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), unique=True, nullable=False)
    deploy_provider: Mapped[str] = mapped_column(String(60), default="render", nullable=False)
    default_deploy_url: Mapped[str] = mapped_column(String(500), default="", nullable=False)
    encrypted_deploy_hook_url: Mapped[str] = mapped_column(Text, default="", nullable=False)
    encrypted_webhook_secret: Mapped[str] = mapped_column(Text, default="", nullable=False)
    auto_deploy_enabled: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    notify_on_failure: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    notify_on_success: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, onupdate=utcnow, nullable=False)

    user: Mapped["User"] = relationship(back_populates="settings")
