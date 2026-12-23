export interface User {
  id: number;
  email: string;
  username: string;
  full_name: string;
  is_active: boolean;
  created_at: string;
}

export interface TokenResponse {
  access_token: string;
  token_type: string;
  user: User;
}

export interface GitHubAccount {
  id: number;
  github_user_id: string;
  login: string;
  avatar_url: string;
  profile_url: string;
  token_preview: string;
  connected_at: string;
  updated_at: string;
}

export interface RemoteRepo {
  id: string;
  name: string;
  full_name: string;
  description: string;
  html_url: string;
  default_branch: string;
  private: boolean;
  language: string;
  updated_at?: string;
}

export interface Branch {
  name: string;
  commit_sha: string;
  protected: boolean;
}

export interface Commit {
  sha: string;
  message: string;
  author: string;
  date?: string;
  url: string;
}

export interface Repository {
  id: number;
  github_repo_id?: string | null;
  name: string;
  full_name: string;
  description: string;
  html_url: string;
  default_branch: string;
  deploy_branch: string;
  workflow_file: string;
  is_private: boolean;
  language: string;
  webhook_id?: string | null;
  webhook_active: boolean;
  auto_deploy: boolean;
  last_commit_sha: string;
  last_commit_message: string;
  last_commit_author: string;
  deployment_status: string;
  deploy_url: string;
  has_deploy_hook: boolean;
  created_at: string;
  updated_at: string;
}

export interface PipelineStage {
  id: number;
  order_index: number;
  name: string;
  key: string;
  status: string;
  summary: string;
  duration_seconds?: number | null;
  started_at?: string | null;
  finished_at?: string | null;
}

export interface PipelineSummary {
  id: number;
  repository_id: number;
  repository_name: string;
  commit_sha: string;
  commit_message: string;
  commit_author: string;
  branch: string;
  trigger: string;
  status: string;
  deployment_status: string;
  github_run_id?: string | null;
  github_run_url: string;
  duration_seconds?: number | null;
  started_at?: string | null;
  finished_at?: string | null;
  created_at: string;
}

export interface PipelineDetail extends PipelineSummary {
  stages: PipelineStage[];
  deployment_url: string;
}

export interface PipelineLog {
  id: number;
  pipeline_id: number;
  stage_key: string;
  level: string;
  message: string;
  timestamp: string;
  repository_name?: string | null;
}

export interface DeploymentRecord {
  id: number;
  repository_id: number;
  repository_name: string;
  pipeline_id?: number | null;
  commit_sha: string;
  commit_message: string;
  branch: string;
  environment: string;
  provider: string;
  status: string;
  deployment_url: string;
  external_deploy_id: string;
  message: string;
  deployed_at?: string | null;
  created_at: string;
}

export interface DeploymentTrendPoint {
  date: string;
  success: number;
  failed: number;
  total: number;
}

export interface ActivityItem {
  id: string;
  type: string;
  title: string;
  subtitle: string;
  status: string;
  timestamp: string;
  link: string;
}

export interface DashboardStats {
  total_repositories: number;
  total_pipelines: number;
  successful_deployments: number;
  failed_deployments: number;
  running_pipelines: number;
  success_rate: number;
  latest_pipeline: PipelineSummary | null;
  recent_pipelines: PipelineSummary[];
  recent_activity: ActivityItem[];
  deployment_trend: DeploymentTrendPoint[];
  integration_status: {
    github_connected: boolean;
    github_login: string;
    deployment_configured: boolean;
    webhook_secret_configured: boolean;
  };
}

export interface EnvVarInfo {
  key: string;
  purpose: string;
  required: boolean;
  configured: boolean;
}

export interface AppSettings {
  deploy_provider: string;
  default_deploy_url: string;
  has_deploy_hook: boolean;
  has_webhook_secret: boolean;
  auto_deploy_enabled: boolean;
  notify_on_failure: boolean;
  notify_on_success: boolean;
  webhook_endpoint: string;
  github_connected: boolean;
  github_login: string;
  server_deployment_configured: boolean;
  server_webhook_secret_configured: boolean;
  required_env_vars: EnvVarInfo[];
  updated_at?: string | null;
}
