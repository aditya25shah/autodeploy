import { useEffect, useState } from 'react';
import { useSearchParams } from 'react-router-dom';
import { Terminal, Search, RefreshCw, Loader2, AlertCircle } from 'lucide-react';
import { api, ApiError } from '../lib/api';
import type { PipelineLog } from '../types';
import { formatLogTime } from '../lib/format';

export function LogsPage() {
  const [searchParams] = useSearchParams();
  const [logs, setLogs] = useState<PipelineLog[]>([]);
  const [pipelineId, setPipelineId] = useState(searchParams.get('pipeline_id') || '');
  const [level, setLevel] = useState('');
  const [stageKey, setStageKey] = useState('');
  const [search, setSearch] = useState('');
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');

  const loadLogs = async () => {
    setLoading(true);
    setError('');
    try {
      const params = new URLSearchParams();
      if (pipelineId.trim()) params.set('pipeline_id', pipelineId.trim());
      if (level) params.set('level', level);
      if (stageKey) params.set('stage_key', stageKey);
      if (search.trim()) params.set('search', search.trim());
      const qs = params.toString() ? `?${params.toString()}` : '';
      const data = await api.get<PipelineLog[]>(`/logs${qs}`);
      setLogs(data);
    } catch (err) {
      setError(err instanceof ApiError ? err.message : 'Failed to load logs.');
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    loadLogs();
  }, [level, stageKey]);

  const handleSearch = (e: React.FormEvent) => {
    e.preventDefault();
    loadLogs();
  };

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-4">
        <div>
          <h1 className="text-xl font-semibold tracking-tight text-zinc-100">Logs</h1>
          <p className="mt-0.5 text-xs text-zinc-400">
            Filterable terminal view of persisted pipeline execution logs.
          </p>
        </div>
        <button
          type="button"
          onClick={loadLogs}
          className="inline-flex items-center gap-1.5 rounded-md border border-[#2b2b31] bg-[#111113] px-3 py-1.5 text-xs font-medium text-zinc-300 hover:bg-[#161619]"
        >
          <RefreshCw className={`h-3.5 w-3.5 ${loading ? 'animate-spin' : ''}`} />
          Refresh
        </button>
      </div>

      {/* Filters */}
      <form
        onSubmit={handleSearch}
        className="flex flex-wrap items-center gap-2 rounded-lg border border-[#242429] bg-[#111113] p-3"
      >
        <div className="relative flex-1 min-w-[200px]">
          <Search className="pointer-events-none absolute left-2.5 top-2 h-3.5 w-3.5 text-zinc-500" />
          <input
            type="text"
            value={search}
            onChange={(e) => setSearch(e.target.value)}
            placeholder="Search log messages..."
            className="w-full rounded-md border border-[#2b2b31] bg-[#0a0a0b] py-1.5 pl-8 pr-3 text-xs text-zinc-200 placeholder-zinc-600 focus:border-zinc-500 focus:outline-none"
          />
        </div>
        <input
          type="text"
          value={pipelineId}
          onChange={(e) => setPipelineId(e.target.value)}
          placeholder="Pipeline ID"
          className="w-28 rounded-md border border-[#2b2b31] bg-[#0a0a0b] px-2.5 py-1.5 text-xs text-zinc-200 placeholder-zinc-600 focus:border-zinc-500 focus:outline-none"
        />
        <select
          value={level}
          onChange={(e) => setLevel(e.target.value)}
          className="rounded-md border border-[#2b2b31] bg-[#0a0a0b] px-2.5 py-1.5 text-xs text-zinc-200 focus:border-zinc-500 focus:outline-none"
        >
          <option value="">All levels</option>
          <option value="INFO">INFO</option>
          <option value="SUCCESS">SUCCESS</option>
          <option value="WARN">WARN</option>
          <option value="ERROR">ERROR</option>
        </select>
        <select
          value={stageKey}
          onChange={(e) => setStageKey(e.target.value)}
          className="rounded-md border border-[#2b2b31] bg-[#0a0a0b] px-2.5 py-1.5 text-xs text-zinc-200 focus:border-zinc-500 focus:outline-none"
        >
          <option value="">All stages</option>
          <option value="system">system</option>
          <option value="checkout">checkout</option>
          <option value="dependencies">dependencies</option>
          <option value="testing">testing</option>
          <option value="quality">quality</option>
          <option value="docker_build">docker_build</option>
          <option value="deploy">deploy</option>
        </select>
        <button
          type="submit"
          className="rounded-md bg-zinc-100 px-3 py-1.5 text-xs font-medium text-zinc-950 hover:bg-white"
        >
          Filter
        </button>
      </form>

      {error && (
        <div className="flex items-center gap-2 rounded-md border border-red-500/30 bg-red-500/10 px-4 py-3 text-xs text-red-400">
          <AlertCircle className="h-4 w-4 shrink-0" />
          {error}
        </div>
      )}

      {/* Terminal panel */}
      <div className="overflow-hidden rounded-lg border border-[#242429] bg-[#0c0c0e]">
        <div className="flex items-center justify-between border-b border-[#242429] bg-[#111113] px-4 py-2.5">
          <div className="flex items-center gap-2 text-xs text-zinc-300">
            <Terminal className="h-3.5 w-3.5" />
            <span className="font-mono">autodeploy.log</span>
          </div>
          <span className="font-mono text-[11px] text-zinc-500">{logs.length} lines</span>
        </div>

        <div className="max-h-[540px] min-h-[300px] overflow-y-auto p-4 font-mono text-[11px] leading-6">
          {loading ? (
            <div className="flex justify-center py-12 text-zinc-500">
              <Loader2 className="h-5 w-5 animate-spin" />
            </div>
          ) : logs.length === 0 ? (
            <p className="text-zinc-500">No log entries match your current filters.</p>
          ) : (
            logs.map((log) => (
              <div
                key={log.id}
                className={`flex gap-3 rounded px-1.5 hover:bg-zinc-900/70 ${
                  log.level === 'ERROR' ? 'bg-red-500/5' : ''
                }`}
              >
                <span className="shrink-0 text-zinc-600">{formatLogTime(log.timestamp)}</span>
                <span className="w-10 shrink-0 text-zinc-500">#{log.pipeline_id}</span>
                <span
                  className={`w-16 shrink-0 font-semibold ${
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
                <span className="w-24 shrink-0 truncate text-zinc-500">{log.stage_key}</span>
                <span className="flex-1 break-words text-zinc-200">{log.message}</span>
              </div>
            ))
          )}
        </div>
      </div>
    </div>
  );
}
