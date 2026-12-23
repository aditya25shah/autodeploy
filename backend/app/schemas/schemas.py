from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field


# ==========================================
# Auth & User
# ==========================================
class UserRegisterRequest(BaseModel):
    email: str = Field(..., min_length=5, max_length=255)
    username: str = Field(..., min_length=3, max_length=100, pattern=r"^[a-zA-Z0-9_-]+$")
    full_name: str = Field(default="", max_length=150)
    password: str = Field(..., min_length=8, max_length=128)


class UserLoginRequest(BaseModel):
    email: str
    password: str


class UserResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    email: str
    username: str
    full_name: str
    is_active: bool
    created_at: datetime


class TokenResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"
    user: UserResponse


# ==========================================
# GitHub Integration
# ==========================================
class GitHubConnectRequest(BaseModel):
    access_token: str = Field(..., min_length=10, description="GitHub Personal Access Token with repo & admin:repo_hook scopes")


class GitHubAccountResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    github_user_id: str
    login: str
    avatar_url: str
    profile_url: str
    token_preview: str
    connected_at: datetime
    updated_at: datetime


class RemoteRepoResponse(BaseModel):
    id: str
    name: str
    full_name: str
    description: str
    html_url: str
    default_branch: str
    private: bool
    language: str
    updated_at: str | None = None


class BranchResponse(BaseModel):
    name: str
    commit_sha: str
    protected: bool = False


class CommitResponse(BaseModel):
    sha: str
    message: str
    author: str
    date: str | None = None
    url: str = ""


# ==========================================
# Repository Management
# ==========================================
class RepositoryConnectRequest(BaseModel):
    full_name: str = Field(..., min_length=3, max_length=300, description="owner/repo")
    deploy_branch: str = Field(default="main", min_length=1, max_length=150)
    workflow_file: str = Field(default="autodeploy-ci.yml", max_length=200)
    auto_deploy: bool = True
    register_webhook: bool = False
    deploy_url: str = Field(default="", max_length=500)
    deploy_hook_url: str = Field(default="", max_length=1000)


class RepositoryUpdateRequest(BaseModel):
    deploy_branch: str | None = Field(default=None, min_length=1, max_length=150)
    workflow_file: str | None = Field(default=None, max_length=200)
    auto_deploy: bool | None = None
    deploy_url: str | None = Field(default=None, max_length=500)
    deploy_hook_url: str | None = Field(default=None, max_length=1000)


class RepositoryResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    github_repo_id: str | None = None
    name: str
    full_name: str
    description: str
    html_url: str
    default_branch: str
    deploy_branch: str
    workflow_file: str
    is_private: bool
    language: str
    webhook_id: str | None = None
    webhook_active: bool
    auto_deploy: bool
    last_commit_sha: str
    last_commit_message: str
    last_commit_author: str
    deployment_status: str
    deploy_url: str
    has_deploy_hook: bool = False
    created_at: datetime
    updated_at: datetime


class TriggerPipelineRequest(BaseModel):
    branch: str | None = None
    commit_sha: str | None = None
    commit_message: str | None = None
    dispatch_github_actions: bool = True


# ==========================================
# Pipeline & Stages
# ==========================================
class PipelineStageResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    order_index: int
    name: str
    key: str
    status: str
    summary: str
    duration_seconds: float | None = None
    started_at: datetime | None = None
    finished_at: datetime | None = None


class PipelineLogResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    pipeline_id: int
    stage_key: str
    level: str
    message: str
    timestamp: datetime
    repository_name: str | None = None


class PipelineSummaryResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    repository_id: int
    repository_name: str = ""
    commit_sha: str
    commit_message: str
    commit_author: str
    branch: str
    trigger: str
    status: str
    deployment_status: str
    github_run_id: str | None = None
    github_run_url: str
    duration_seconds: float | None = None
    started_at: datetime | None = None
    finished_at: datetime | None = None
    created_at: datetime


class PipelineDetailResponse(PipelineSummaryResponse):
    stages: list[PipelineStageResponse] = []
    deployment_url: str = ""


class PipelineCallbackRequest(BaseModel):
    """Callback sent by GitHub Actions workflow to report real stage & log status."""

    pipeline_id: int
    stage_key: str
    stage_status: str  # running | success | failed | skipped
    summary: str = ""
    log_level: str = "INFO"
    log_message: str = ""
    duration_seconds: float | None = None
    github_run_id: str | None = None
    github_run_url: str = ""
    finish_pipeline: bool = False
    trigger_deploy: bool = False


# ==========================================
# Deployments
# ==========================================
class DeploymentResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    repository_id: int
    repository_name: str = ""
    pipeline_id: int | None = None
    commit_sha: str
    commit_message: str
    branch: str
    environment: str
    provider: str
    status: str
    deployment_url: str
    external_deploy_id: str
    message: str
    deployed_at: datetime | None = None
    created_at: datetime


# ==========================================
# Analytics / Dashboard
# ==========================================
class DeploymentTrendPoint(BaseModel):
    date: str
    success: int
    failed: int
    total: int


class ActivityItem(BaseModel):
    id: str
    type: str  # pipeline | deployment | repository
    title: str
    subtitle: str
    status: str
    timestamp: datetime
    link: str


class DashboardStatsResponse(BaseModel):
    total_repositories: int
    total_pipelines: int
    successful_deployments: int
    failed_deployments: int
    running_pipelines: int
    success_rate: float
    latest_pipeline: PipelineSummaryResponse | None = None
    recent_pipelines: list[PipelineSummaryResponse] = []
    recent_activity: list[ActivityItem] = []
    deployment_trend: list[DeploymentTrendPoint] = []
    integration_status: dict


# ==========================================
# Settings
# ==========================================
class AppSettingsUpdateRequest(BaseModel):
    deploy_provider: str | None = Field(default=None, max_length=60)
    default_deploy_url: str | None = Field(default=None, max_length=500)
    deploy_hook_url: str | None = Field(default=None, max_length=1000)
    webhook_secret: str | None = Field(default=None, max_length=500)
    auto_deploy_enabled: bool | None = None
    notify_on_failure: bool | None = None
    notify_on_success: bool | None = None


class AppSettingsResponse(BaseModel):
    deploy_provider: str
    default_deploy_url: str
    has_deploy_hook: bool
    has_webhook_secret: bool
    auto_deploy_enabled: bool
    notify_on_failure: bool
    notify_on_success: bool
    webhook_endpoint: str
    github_connected: bool
    github_login: str = ""
    server_deployment_configured: bool
    server_webhook_secret_configured: bool
    required_env_vars: list[dict]
    updated_at: datetime | None = None


# ==========================================
# Generic Pagination
# ==========================================
class PaginatedResponse(BaseModel):
    items: list
    total: int
    page: int
    page_size: int
