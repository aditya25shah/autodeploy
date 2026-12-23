import { useEffect, useState } from 'react';
import { Link, useNavigate, useParams } from 'react-router-dom';
import {
  ArrowLeft,
  RotateCcw,
  Rocket,
  ExternalLink,
  Terminal,
  Loader2,
  AlertCircle,
  CheckCircle2,
  XCircle,
  Clock,
  Slash,
  ShieldAlert,
} from 'lucide-react';
import { api, ApiError } from '../lib/api';
import type { DeploymentRecord, PipelineDetail, PipelineLog } from '../types';
import { StatusBadge } from '../components/StatusBadge';
import { formatDuration, formatLogTime, formatTimestamp, shortSha } from '../lib/format';

function StageIcon({ status }: { status: string }) {
  switch (status) {
    case 'success':
      return <CheckCircle2 className="h-4 w-4 text-emerald-400" />;
    case 'failed':
      return <XCircle className="h-4 w-4 text-red-400" />;
    case 'running':
      return <Loader2 className="h-4 w-4 animate-spin text-amber-400" />;
    case 'blocked':
      return <ShieldAlert className="h-4 w-4 text-red-400" />;
    case 'skipped':
      return <Slash className="h-4 w-4 text-zinc-500" />;
    default:
      return <Clock className="h-4 w-4 text-zinc-500" />;
  }
}

export function PipelineDetailPage() {
  const { id } = useParams<{ id: string }>();
  const navigate = useNavigate();
  const [pipeline, setPipeline] = useState<PipelineDetail | null>(null);
  const [logs, setLogs] = useState<PipelineLog[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');
  const [notice, setNotice] = useState('');
  const [busy, setBusy] = useState(false);

  const loadData = async () => {
    if (!id) return;
    setLoading(true);
    setError('');
    try {
      const [detail, logEntries] = await Promise.all([
        api.get<PipelineDetail>(`/pipelines/${id}`),
        api.get<PipelineLog[]>(`/pipelines/${id}/logs`),
      ]);
      setPipeline(detail);
      setLogs(logEntries);
    } catch (err) {
      setError(err instanceof ApiError ? err.message : 'Failed to load pipeline details.');
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    loadData();
  }, [id]);

  const handleRetry = async () => {
    if (!pipeline) return;
    setBusy(true);
    setError('');
    try {
      const next = await api.post<PipelineDetail>(`/pipelines/${pipeline.id}/retry`);
      navigate(`/pipelines/${next.id}`);
    } catch (err) {
      setError(err instanceof ApiError ? err.message : 'Retry failed.');
    } finally {
      setBusy(false);
    }
  };

  const handleDeploy = async () => {
    if (!pipeline) return;
    setBusy(true);
    setError('');
    setNotice('');
    try {
      const rec = await api.post<DeploymentRecord>(`/deployments/from-pipeline/${pipeline.id}`);
      setNotice(`Deployment status: ${rec.status.toUpperCase()} — ${rec.message}`);
      await loadData();
    } catch (err) {
      setError(err instanceof ApiError ? err.message : 'Deployment trigger failed.');
    } finally {
      setBusy(false);
    }
  };

  if (loading && !pipeline) {
    return (
      <div className="flex justify-center py-20 text-zinc-500">
        <Loader2 className="h-5 w-5 animate-spin" />
      </div>
    );
  }

  if (!pipeline) {
    return (
      <div className="space-y-4">
        <Link to="/pipelines" className="inline-flex items-center gap-1.5 text-xs text-zinc-400 hover:text-zinc-200">
          <ArrowLeft className="h-3.5 w-3.5" /> Back to Pipelines
        </Link>
        <div className="rounded-md border border-red-500/30 bg-red-500/10 p-4 text-xs text-red-400">
          {error || 'Pipeline execution not found.'}
        </div>
      </div>
    );
  }

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-start justify-between gap-4">
        <div>
          <Link to="/pipelines" className="inline-flex items-center gap-1.5 text-xs text-zinc-400 hover:text-zinc-200">
            <ArrowLeft className="h-3.5 w-3.5" /> Back to Pipelines
          </Link>
          <div className="mt-2 flex flex-wrap items-center gap-3">
            <h1 className="text-xl font-semibold tracking-tight text-zinc-100">
              Pipeline #{pipeline.id}
            </h1>
            <StatusBadge status={pipeline.status} size="md" />
          </div>
          <p className="mt-1 text-xs text-zinc-400">
            {pipeline.repository_name} · <span className="font-mono text-zinc-300">{pipeline.branch}</span> ·{' '}
            <span className="font-mono text-zinc-300">{shortSha(pipeline.commit_sha)}</span>
          </p>
        </div>

        <div className="flex flex-wrap items-center gap-2">
          {pipeline.github_run_url && (
            <a
              href={pipeline.github_run_url}
              target="_blank"
              rel="noreferrer"
              className="inline-flex items-center gap-1.5 rounded-md border border-[#2b2b31] bg-[#111113] px-3 py-1.5 text-xs font-medium text-zinc-300 hover:bg-[#161619]"
            >
              GitHub Run
              <ExternalLink className="h-3 w-3" />
            </a>
          )}
          <button
            type="button"
            disabled={busy}
            onClick={handleRetry}
            className="inline-flex items-center gap-1.5 rounded-md border border-[#2b2b31] bg-[#111113] px-3 py-1.5 text-xs font-medium text-zinc-200 hover:bg-[#161619] disabled:opacity-50"
          >
            <RotateCcw className="h-3.5 w-3.5" />
            Retry
          </button>
          <button
            type="button"
            disabled={busy || pipeline.status === 'failed'}
            onClick={handleDeploy}
            className="inline-flex items-center gap-1.5 rounded-md bg-zinc-100 px-3 py-1.5 text-xs font-medium text-zinc-950 hover:bg-white disabled:opacity-40"
          >
            <Rocket className="h-3.5 w-3.5" />
            Trigger Deploy
          </button>
        </div>
      </div>

      {error && (
        <div className="flex items-center gap-2 rounded-md border border-red-500/30 bg-red-500/10 px-4 py-3 text-xs text-red-400">
          <AlertCircle className="h-4 w-4 shrink-0" />
          {error}
        </div>
      )}

      {notice && (
        <div className="rounded-md border border-[#2b2b31] bg-[#161619] px-4 py-3 text-xs text-zinc-200">
          {notice}
        </div>
      )}

      {/* Metadata grid */}
      <div className="grid gap-3 rounded-lg border border-[#242429] bg-[#111113] p-4 sm:grid-cols-2 lg:grid-cols-4">
        <div>
          <span className="text-[11px] text-zinc-500">Commit Message</span>
          <p className="mt-1 truncate text-xs text-zinc-200">{pipeline.commit_message}</p>
        </div>
        <div>
          <span className="text-[11px] text-zinc-500">Triggered</span>
          <p className="mt-1 text-xs text-zinc-200">{formatTimestamp(pipeline.created_at)}</p>
        </div>
        <div>
          <span className="text-[11px] text-zinc-500">Build Duration</span>
          <p className="mt-1 font-mono text-xs text-zinc-200">
            {formatDuration(pipeline.duration_seconds)}
          </p>
        </div>
        <div>
          <span className="text-[11px] text-zinc-500">Deployment Status</span>
          <div className="mt-1">
            <StatusBadge status={pipeline.deployment_status} />
          </div>
        </div>
      </div>

      {/* 6 Pipeline Stages */}
      <div className="rounded-lg border border-[#242429] bg-[#111113]">
        <div className="border-b border-[#242429] px-5 py-3.5">
          <h2 className="text-sm font-medium text-zinc-100">Pipeline Stages</h2>
          <p className="text-xs text-zinc-500">
            Deployment is strictly gated on all prior CI stages succeeding.
          </p>
        </div>
        <div className="divide-y divide-[#242429]">
          {pipeline.stages.map((stage, idx) => (
            <div
              key={stage.id}
              className="flex flex-wrap items-center justify-between gap-4 px-5 py-3.5"
            >
              <div className="flex items-center gap-3">
                <span className="font-mono text-[11px] text-zinc-500">0{idx + 1}</span>
                <StageIcon status={stage.status} />
                <div>
                  <p className="text-xs font-medium text-zinc-200">{stage.name}</p>
                  {stage.summary && (
                    <p className="mt-0.5 text-[11px] text-zinc-500">{stage.summary}</p>
                  )}
                </div>
              </div>
              <div className="flex items-center gap-4">
                <span className="font-mono text-[11px] text-zinc-500">
                  {formatDuration(stage.duration_seconds)}
                </span>
                <StatusBadge status={stage.status} />
              </div>
            </div>
          ))}
        </div>
      </div>

      {/* Execution Logs */}
      <div className="overflow-hidden rounded-lg border border-[#242429] bg-[#0c0c0e]">
        <div className="flex items-center justify-between border-b border-[#242429] bg-[#111113] px-4 py-2.5">
          <div className="flex items-center gap-2 text-xs font-medium text-zinc-300">
            <Terminal className="h-3.5 w-3.5" />
            Pipeline Logs ({logs.length})
          </div>
          <Link to={`/logs?pipeline_id=${pipeline.id}`} className="text-[11px] text-zinc-400 hover:text-zinc-200">
            Open full log viewer
          </Link>
        </div>
        <div className="max-h-80 overflow-y-auto p-4 font-mono text-[11px] leading-6">
          {logs.length === 0 ? (
            <p className="text-zinc-500">No log lines recorded for this execution yet.</p>
          ) : (
            logs.map((log) => (
              <div key={log.id} className="flex gap-3">
                <span className="shrink-0 text-zinc-600">{formatLogTime(log.timestamp)}</span>
                <span
                  className={`w-14 shrink-0 font-semibold ${
                    log.level === 'ERROR'
                      ? 'text-red-400'
                      : log.level === 'WARN'
                        ? 'text-amber-400'
                        : log.level === 'SUCCESS'
                          ? 'text-emerald-400'
                          : 'text-zinc-400'
                  }`}
                >
                  [{log.level}]
                </span>
                <span className="shrink-0 text-zinc-500">{log.stage_key}:</span>
                <span className="text-zinc-200 break-words">{log.message}</span>
              </div>
            ))
          )}
        </div>
      </div>
    </div>
  );
}
