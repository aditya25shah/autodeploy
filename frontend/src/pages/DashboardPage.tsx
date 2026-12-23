import { useEffect, useState } from 'react';
import { Link } from 'react-router-dom';
import {
  GitBranch,
  Workflow,
  CheckCircle2,
  XCircle,
  RefreshCw,
  ArrowRight,
  AlertCircle,
  Github,
} from 'lucide-react';
import { api, ApiError } from '../lib/api';
import type { DashboardStats } from '../types';
import { StatCard } from '../components/StatCard';
import { StatusBadge } from '../components/StatusBadge';
import { EmptyState } from '../components/EmptyState';
import { formatDuration, formatRelativeTime, shortSha } from '../lib/format';

export function DashboardPage() {
  const [stats, setStats] = useState<DashboardStats | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');

  const loadStats = async () => {
    setLoading(true);
    setError('');
    try {
      const data = await api.get<DashboardStats>('/analytics/dashboard');
      setStats(data);
    } catch (err) {
      setError(err instanceof ApiError ? err.message : 'Failed to load dashboard data.');
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    loadStats();
  }, []);

  if (loading && !stats) {
    return (
      <div className="space-y-6">
        <div className="h-8 w-48 animate-pulse rounded bg-zinc-800/60" />
        <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
          {[1, 2, 3, 4].map((i) => (
            <div key={i} className="h-24 animate-pulse rounded-lg border border-[#242429] bg-[#111113]" />
          ))}
        </div>
      </div>
    );
  }

  const maxTrend = Math.max(
    1,
    ...(stats?.deployment_trend.map((p) => p.total) || [1])
  );

  return (
    <div className="space-y-6">
      {/* Header */}
      <div className="flex flex-wrap items-center justify-between gap-4">
        <div>
          <h1 className="text-xl font-semibold tracking-tight text-zinc-100">Dashboard</h1>
          <p className="mt-0.5 text-xs text-zinc-400">
            Live overview of connected repositories, pipeline runs, and deployments.
          </p>
        </div>
        <div className="flex items-center gap-2">
          <button
            type="button"
            onClick={loadStats}
            className="inline-flex items-center gap-1.5 rounded-md border border-[#2b2b31] bg-[#111113] px-3 py-1.5 text-xs font-medium text-zinc-300 transition-colors hover:bg-[#161619]"
          >
            <RefreshCw className={`h-3.5 w-3.5 ${loading ? 'animate-spin' : ''}`} />
            Refresh
          </button>
          <Link
            to="/repositories"
            className="inline-flex items-center gap-1.5 rounded-md bg-zinc-100 px-3 py-1.5 text-xs font-medium text-zinc-950 transition-colors hover:bg-white"
          >
            Connect Repository
          </Link>
        </div>
      </div>

      {error && (
        <div className="flex items-center gap-2 rounded-md border border-red-500/30 bg-red-500/10 px-4 py-3 text-xs text-red-400">
          <AlertCircle className="h-4 w-4 shrink-0" />
          {error}
        </div>
      )}

      {/* Integration status notice */}
      {stats && (!stats.integration_status.github_connected || !stats.integration_status.deployment_configured) && (
        <div className="flex flex-wrap items-center justify-between gap-3 rounded-lg border border-amber-500/20 bg-amber-500/5 px-4 py-3">
          <div className="flex items-center gap-2.5 text-xs text-amber-200/90">
            <Github className="h-4 w-4 shrink-0 text-amber-400" />
            <span>
              {!stats.integration_status.github_connected
                ? 'Connect your GitHub token in Settings to fetch repositories and dispatch Actions workflows.'
                : 'External deployment hook is not configured yet. Pipelines will run CI checks and skip external deploy until configured.'}
            </span>
          </div>
          <Link
            to="/settings"
            className="inline-flex items-center gap-1 text-xs font-medium text-amber-300 hover:underline"
          >
            Configure
            <ArrowRight className="h-3 w-3" />
          </Link>
        </div>
      )}

      {/* Metrics */}
      {stats && (
        <>
          <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
            <StatCard
              label="Connected Repositories"
              value={stats.total_repositories}
              sublabel={stats.integration_status.github_connected ? `GitHub: @${stats.integration_status.github_login}` : 'GitHub not connected'}
              icon={GitBranch}
            />
            <StatCard
              label="Pipeline Executions"
              value={stats.total_pipelines}
              sublabel={`${stats.running_pipelines} currently active · ${stats.success_rate}% pass rate`}
              icon={Workflow}
              tone={stats.running_pipelines > 0 ? 'warning' : 'default'}
            />
            <StatCard
              label="Successful Deployments"
              value={stats.successful_deployments}
              sublabel="Verified after CI passed"
              icon={CheckCircle2}
              tone="success"
            />
            <StatCard
              label="Failed / Blocked"
              value={stats.failed_deployments}
              sublabel="Prevented from bad deploys"
              icon={XCircle}
              tone={stats.failed_deployments > 0 ? 'danger' : 'default'}
            />
          </div>

          {/* Trend + Latest Pipeline */}
          <div className="grid gap-4 lg:grid-cols-3">
            <div className="rounded-lg border border-[#242429] bg-[#111113] p-5 lg:col-span-2">
              <div className="flex items-center justify-between">
                <div>
                  <h2 className="text-sm font-medium text-zinc-100">7-Day Pipeline Activity</h2>
                  <p className="text-xs text-zinc-500">Executions grouped by outcome from database records</p>
                </div>
                <div className="flex items-center gap-3 text-[11px] text-zinc-400">
                  <span className="flex items-center gap-1.5">
                    <span className="h-2 w-2 rounded-sm bg-emerald-500" />
                    Success
                  </span>
                  <span className="flex items-center gap-1.5">
                    <span className="h-2 w-2 rounded-sm bg-red-500" />
                    Failed
                  </span>
                </div>
              </div>

              <div className="mt-6 flex h-36 items-end justify-between gap-2">
                {stats.deployment_trend.map((pt) => {
                  const totalH = Math.round((pt.total / maxTrend) * 100);
                  const successH = pt.total > 0 ? Math.round((pt.success / maxTrend) * 100) : 0;
                  const failedH = pt.total > 0 ? Math.round((pt.failed / maxTrend) * 100) : 0;
                  const label = pt.date.slice(5);
                  return (
                    <div key={pt.date} className="flex flex-1 flex-col items-center gap-2">
                      <div className="flex h-28 w-full max-w-[44px] flex-col justify-end overflow-hidden rounded bg-[#18181b]">
                        {failedH > 0 && (
                          <div
                            style={{ height: `${failedH}%` }}
                            className="w-full bg-red-500/80 transition-all"
                            title={`${pt.failed} failed`}
                          />
                        )}
                        {successH > 0 && (
                          <div
                            style={{ height: `${successH}%` }}
                            className="w-full bg-emerald-500/80 transition-all"
                            title={`${pt.success} succeeded`}
                          />
                        )}
                        {pt.total > 0 && successH === 0 && failedH === 0 && (
                          <div
                            style={{ height: `${Math.max(10, totalH)}%` }}
                            className="w-full bg-zinc-600 transition-all"
                            title={`${pt.total} queued/running`}
                          />
                        )}
                      </div>
                      <span className="font-mono text-[10px] text-zinc-500">{label}</span>
                    </div>
                  );
                })}
              </div>
            </div>

            {/* Latest pipeline card */}
            <div className="rounded-lg border border-[#242429] bg-[#111113] p-5">
              <h2 className="text-sm font-medium text-zinc-100">Latest Pipeline</h2>
              {stats.latest_pipeline ? (
                <div className="mt-4 space-y-3">
                  <div className="flex items-center justify-between">
                    <span className="truncate text-xs font-medium text-zinc-200">
                      {stats.latest_pipeline.repository_name}
                    </span>
                    <StatusBadge status={stats.latest_pipeline.status} />
                  </div>
                  <p className="line-clamp-2 text-xs text-zinc-400">
                    {stats.latest_pipeline.commit_message}
                  </p>
                  <div className="space-y-1.5 border-t border-[#242429] pt-3 text-xs">
                    <div className="flex justify-between">
                      <span className="text-zinc-500">Branch</span>
                      <span className="font-mono text-zinc-300">{stats.latest_pipeline.branch}</span>
                    </div>
                    <div className="flex justify-between">
                      <span className="text-zinc-500">Commit</span>
                      <span className="font-mono text-zinc-300">{shortSha(stats.latest_pipeline.commit_sha)}</span>
                    </div>
                    <div className="flex justify-between">
                      <span className="text-zinc-500">Duration</span>
                      <span className="font-mono text-zinc-300">
                        {formatDuration(stats.latest_pipeline.duration_seconds)}
                      </span>
                    </div>
                    <div className="flex justify-between">
                      <span className="text-zinc-500">Triggered</span>
                      <span className="text-zinc-300">
                        {formatRelativeTime(stats.latest_pipeline.created_at)}
                      </span>
                    </div>
                  </div>
                  <Link
                    to={`/pipelines/${stats.latest_pipeline.id}`}
                    className="mt-2 inline-flex w-full items-center justify-center gap-1.5 rounded-md border border-[#2b2b31] bg-[#161619] px-3 py-1.5 text-xs font-medium text-zinc-200 transition-colors hover:bg-zinc-800"
                  >
                    Inspect Pipeline
                    <ArrowRight className="h-3.5 w-3.5" />
                  </Link>
                </div>
              ) : (
                <p className="mt-4 text-xs text-zinc-500">
                  No pipeline executions recorded yet. Connect a repository and push code or trigger
                  a build manually.
                </p>
              )}
            </div>
          </div>

          {/* Recent Pipelines & Activity */}
          <div className="grid gap-4 lg:grid-cols-3">
            <div className="rounded-lg border border-[#242429] bg-[#111113] lg:col-span-2">
              <div className="flex items-center justify-between border-b border-[#242429] px-5 py-3.5">
                <h2 className="text-sm font-medium text-zinc-100">Recent Pipelines</h2>
                <Link to="/pipelines" className="text-xs text-zinc-400 hover:text-zinc-200">
                  View all
                </Link>
              </div>
              {stats.recent_pipelines.length === 0 ? (
                <div className="p-5">
                  <EmptyState
                    icon={Workflow}
                    title="No pipelines yet"
                    description="Connect a GitHub repository and trigger your first automated CI/CD pipeline."
                    action={
                      <Link
                        to="/repositories"
                        className="inline-flex items-center gap-1.5 rounded-md bg-zinc-100 px-3 py-1.5 text-xs font-medium text-zinc-950 hover:bg-white"
                      >
                        Go to Repositories
                      </Link>
                    }
                  />
                </div>
              ) : (
                <div className="divide-y divide-[#242429]">
                  {stats.recent_pipelines.map((p) => (
                    <Link
                      key={p.id}
                      to={`/pipelines/${p.id}`}
                      className="flex items-center justify-between gap-4 px-5 py-3 transition-colors hover:bg-[#161619]"
                    >
                      <div className="min-w-0 flex-1">
                        <div className="flex items-center gap-2">
                          <span className="truncate text-xs font-medium text-zinc-200">
                            {p.repository_name}
                          </span>
                          <span className="rounded border border-[#2b2b31] bg-[#0a0a0b] px-1.5 py-0.5 font-mono text-[10px] text-zinc-400">
                            {p.branch}
                          </span>
                        </div>
                        <p className="mt-0.5 truncate text-[11px] text-zinc-500">
                          <span className="font-mono text-zinc-400">{shortSha(p.commit_sha)}</span> ·{' '}
                          {p.commit_message}
                        </p>
                      </div>
                      <div className="flex shrink-0 items-center gap-3">
                        <span className="hidden font-mono text-[11px] text-zinc-500 sm:inline">
                          {formatRelativeTime(p.created_at)}
                        </span>
                        <StatusBadge status={p.status} />
                      </div>
                    </Link>
                  ))}
                </div>
              )}
            </div>

            <div className="rounded-lg border border-[#242429] bg-[#111113]">
              <div className="border-b border-[#242429] px-5 py-3.5">
                <h2 className="text-sm font-medium text-zinc-100">Recent Activity</h2>
              </div>
              {stats.recent_activity.length === 0 ? (
                <p className="px-5 py-8 text-center text-xs text-zinc-500">No recent activity.</p>
              ) : (
                <div className="divide-y divide-[#242429]">
                  {stats.recent_activity.map((item) => (
                    <Link
                      key={item.id}
                      to={item.link}
                      className="block px-5 py-3 transition-colors hover:bg-[#161619]"
                    >
                      <div className="flex items-center justify-between gap-2">
                        <span className="truncate text-xs font-medium text-zinc-200">
                          {item.title}
                        </span>
                        <span className="shrink-0 text-[10px] text-zinc-500">
                          {formatRelativeTime(item.timestamp)}
                        </span>
                      </div>
                      <p className="mt-0.5 truncate text-[11px] text-zinc-500">{item.subtitle}</p>
                    </Link>
                  ))}
                </div>
              )}
            </div>
          </div>
        </>
      )}
    </div>
  );
}
