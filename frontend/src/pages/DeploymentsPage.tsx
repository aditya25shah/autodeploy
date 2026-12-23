import { useEffect, useState } from 'react';
import { Link } from 'react-router-dom';
import { Rocket, ExternalLink, RefreshCw, Loader2, AlertCircle } from 'lucide-react';
import { api, ApiError } from '../lib/api';
import type { DeploymentRecord } from '../types';
import { StatusBadge } from '../components/StatusBadge';
import { EmptyState } from '../components/EmptyState';
import { Modal } from '../components/Modal';
import { formatTimestamp, shortSha } from '../lib/format';

export function DeploymentsPage() {
  const [deployments, setDeployments] = useState<DeploymentRecord[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');
  const [selected, setSelected] = useState<DeploymentRecord | null>(null);

  const loadDeployments = async () => {
    setLoading(true);
    setError('');
    try {
      const data = await api.get<DeploymentRecord[]>('/deployments');
      setDeployments(data);
    } catch (err) {
      setError(err instanceof ApiError ? err.message : 'Failed to load deployments.');
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    loadDeployments();
  }, []);

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-4">
        <div>
          <h1 className="text-xl font-semibold tracking-tight text-zinc-100">Deployments</h1>
          <p className="mt-0.5 text-xs text-zinc-400">
            Persisted history of production deployments, blocked builds, and target URLs.
          </p>
        </div>
        <button
          type="button"
          onClick={loadDeployments}
          className="inline-flex items-center gap-1.5 rounded-md border border-[#2b2b31] bg-[#111113] px-3 py-1.5 text-xs font-medium text-zinc-300 hover:bg-[#161619]"
        >
          <RefreshCw className={`h-3.5 w-3.5 ${loading ? 'animate-spin' : ''}`} />
          Refresh
        </button>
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
      ) : deployments.length === 0 ? (
        <EmptyState
          icon={Rocket}
          title="No deployments recorded yet"
          description="Deployments appear here automatically after a pipeline finishes its CI stages."
        />
      ) : (
        <div className="overflow-hidden rounded-lg border border-[#242429] bg-[#111113]">
          <div className="overflow-x-auto">
            <table className="w-full text-left text-xs">
              <thead className="border-b border-[#242429] bg-[#0e0e10] text-[11px] font-medium text-zinc-500">
                <tr>
                  <th className="px-4 py-3">Repository</th>
                  <th className="px-4 py-3">Commit</th>
                  <th className="px-4 py-3">Provider</th>
                  <th className="px-4 py-3">Status</th>
                  <th className="px-4 py-3">URL</th>
                  <th className="px-4 py-3 text-right">Timestamp</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-[#242429]">
                {deployments.map((d) => (
                  <tr
                    key={d.id}
                    onClick={() => setSelected(d)}
                    className="cursor-pointer transition-colors hover:bg-[#161619]"
                  >
                    <td className="px-4 py-3">
                      <span className="font-medium text-zinc-100">{d.repository_name}</span>
                      <span className="ml-2 font-mono text-[10px] text-zinc-500">{d.branch}</span>
                    </td>
                    <td className="px-4 py-3 font-mono text-zinc-300">{shortSha(d.commit_sha)}</td>
                    <td className="px-4 py-3 capitalize text-zinc-400">{d.provider}</td>
                    <td className="px-4 py-3">
                      <StatusBadge status={d.status} />
                    </td>
                    <td className="px-4 py-3" onClick={(e) => e.stopPropagation()}>
                      {d.deployment_url ? (
                        <a
                          href={d.deployment_url}
                          target="_blank"
                          rel="noreferrer"
                          className="inline-flex items-center gap-1 text-zinc-300 hover:underline"
                        >
                          Open
                          <ExternalLink className="h-3 w-3" />
                        </a>
                      ) : (
                        <span className="text-zinc-600">—</span>
                      )}
                    </td>
                    <td className="px-4 py-3 text-right text-zinc-500">
                      {formatTimestamp(d.deployed_at || d.created_at)}
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </div>
      )}

      <Modal
        open={Boolean(selected)}
        onClose={() => setSelected(null)}
        title={selected ? `Deployment #${selected.id}` : 'Deployment'}
        description={selected?.repository_name}
      >
        {selected && (
          <div className="space-y-4 text-xs">
            <div className="flex items-center justify-between">
              <span className="text-zinc-400">Status</span>
              <StatusBadge status={selected.status} size="md" />
            </div>
            <div className="grid grid-cols-2 gap-3 rounded-md border border-[#242429] bg-[#0a0a0b] p-3">
              <div>
                <span className="text-[11px] text-zinc-500">Branch</span>
                <p className="mt-0.5 font-mono text-zinc-200">{selected.branch}</p>
              </div>
              <div>
                <span className="text-[11px] text-zinc-500">Commit</span>
                <p className="mt-0.5 font-mono text-zinc-200">{shortSha(selected.commit_sha)}</p>
              </div>
              <div>
                <span className="text-[11px] text-zinc-500">Provider</span>
                <p className="mt-0.5 capitalize text-zinc-200">{selected.provider}</p>
              </div>
              <div>
                <span className="text-[11px] text-zinc-500">Environment</span>
                <p className="mt-0.5 capitalize text-zinc-200">{selected.environment}</p>
              </div>
            </div>
            <div>
              <span className="text-[11px] text-zinc-500">Details</span>
              <p className="mt-1 rounded-md border border-[#242429] bg-[#0a0a0b] p-3 text-zinc-300">
                {selected.message || 'No additional details.'}
              </p>
            </div>
            <div className="flex items-center justify-between pt-2">
              {selected.pipeline_id ? (
                <Link
                  to={`/pipelines/${selected.pipeline_id}`}
                  className="text-xs text-zinc-300 hover:underline"
                >
                  Inspect Pipeline #{selected.pipeline_id}
                </Link>
              ) : (
                <span />
              )}
              {selected.deployment_url && (
                <a
                  href={selected.deployment_url}
                  target="_blank"
                  rel="noreferrer"
                  className="inline-flex items-center gap-1.5 rounded-md bg-zinc-100 px-3 py-1.5 text-xs font-medium text-zinc-950 hover:bg-white"
                >
                  Open Deployment
                  <ExternalLink className="h-3 w-3" />
                </a>
              )}
            </div>
          </div>
        )}
      </Modal>
    </div>
  );
}
