import { useEffect, useState } from 'react';
import { Link } from 'react-router-dom';
import { Workflow, RefreshCw, Loader2, AlertCircle } from 'lucide-react';
import { api, ApiError } from '../lib/api';
import type { PipelineSummary } from '../types';
import { StatusBadge } from '../components/StatusBadge';
import { EmptyState } from '../components/EmptyState';
import { formatDuration, formatRelativeTime, shortSha } from '../lib/format';

export function PipelinesPage() {
  const [pipelines, setPipelines] = useState<PipelineSummary[]>([]);
  const [statusFilter, setStatusFilter] = useState('');
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');

  const loadPipelines = async () => {
    setLoading(true);
    setError('');
    try {
      const query = statusFilter ? `?status=${encodeURIComponent(statusFilter)}` : '';
      const data = await api.get<PipelineSummary[]>(`/pipelines${query}`);
      setPipelines(data);
    } catch (err) {
      setError(err instanceof ApiError ? err.message : 'Failed to load pipelines.');
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    loadPipelines();
  }, [statusFilter]);

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-4">
        <div>
          <h1 className="text-xl font-semibold tracking-tight text-zinc-100">Pipelines</h1>
          <p className="mt-0.5 text-xs text-zinc-400">
            Inspect CI/CD executions, stage outcomes, commit metadata, and durations.
          </p>
        </div>
        <div className="flex items-center gap-2">
          <select
            value={statusFilter}
            onChange={(e) => setStatusFilter(e.target.value)}
            className="rounded-md border border-[#2b2b31] bg-[#111113] px-3 py-1.5 text-xs text-zinc-200 focus:border-zinc-500 focus:outline-none"
          >
            <option value="">All statuses</option>
            <option value="queued">Queued</option>
            <option value="running">Running</option>
            <option value="success">Success</option>
            <option value="failed">Failed</option>
          </select>
          <button
            type="button"
            onClick={loadPipelines}
            className="inline-flex items-center gap-1.5 rounded-md border border-[#2b2b31] bg-[#111113] px-3 py-1.5 text-xs font-medium text-zinc-300 hover:bg-[#161619]"
          >
            <RefreshCw className={`h-3.5 w-3.5 ${loading ? 'animate-spin' : ''}`} />
            Refresh
          </button>
        </div>
      </div>

      {error && (
        <div className="flex items-center gap-2 rounded-md border border-red-500/30 bg-red-500/10 px-4 py-3 text-xs text-red-400">
          <AlertCircle className="h-4 w-4 shrink-0" />
          {error}
        </div>
      )}

      {loading ? (
        <div className="flex justify-center py-16 text-zinc-500">
          <Loader2 className="h-5 w-5 animate-spin" />
        </div>
      ) : pipelines.length === 0 ? (
        <EmptyState
          icon={Workflow}
          title="No pipeline executions found"
          description="Trigger a pipeline from the Repositories page or push code to a connected branch."
          action={
            <Link
              to="/repositories"
              className="rounded-md bg-zinc-100 px-3.5 py-1.5 text-xs font-medium text-zinc-950 hover:bg-white"
            >
              View Repositories
            </Link>
          }
        />
      ) : (
        <div className="overflow-hidden rounded-lg border border-[#242429] bg-[#111113]">
          <div className="overflow-x-auto">
            <table className="w-full text-left text-xs">
              <thead className="border-b border-[#242429] bg-[#0e0e10] text-[11px] font-medium text-zinc-500">
                <tr>
                  <th className="px-4 py-3">Pipeline</th>
                  <th className="px-4 py-3">Branch</th>
                  <th className="px-4 py-3">Commit</th>
                  <th className="px-4 py-3">Status</th>
                  <th className="px-4 py-3">Deploy</th>
                  <th className="px-4 py-3">Duration</th>
                  <th className="px-4 py-3 text-right">Triggered</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-[#242429]">
                {pipelines.map((p) => (
                  <tr key={p.id} className="transition-colors hover:bg-[#161619]">
                    <td className="px-4 py-3">
                      <Link
                        to={`/pipelines/${p.id}`}
                        className="font-medium text-zinc-100 hover:underline"
                      >
                        #{p.id} · {p.repository_name}
                      </Link>
                      <p className="mt-0.5 max-w-xs truncate text-[11px] text-zinc-500">
                        {p.commit_message}
                      </p>
                    </td>
                    <td className="px-4 py-3 font-mono text-zinc-300">{p.branch}</td>
                    <td className="px-4 py-3 font-mono text-zinc-400">{shortSha(p.commit_sha)}</td>
                    <td className="px-4 py-3">
                      <StatusBadge status={p.status} />
                    </td>
                    <td className="px-4 py-3">
                      <StatusBadge status={p.deployment_status} />
                    </td>
                    <td className="px-4 py-3 font-mono text-zinc-400">
                      {formatDuration(p.duration_seconds)}
                    </td>
                    <td className="px-4 py-3 text-right text-zinc-500">
                      {formatRelativeTime(p.created_at)}
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </div>
      )}
    </div>
  );
}
