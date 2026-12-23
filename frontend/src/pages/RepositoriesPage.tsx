import { useEffect, useState } from 'react';
import { useNavigate } from 'react-router-dom';
import {
  GitBranch,
  Plus,
  Play,
  Trash2,
  ExternalLink,
  Webhook,
  Loader2,
  AlertCircle,
  CheckCircle2,
} from 'lucide-react';
import { api, ApiError } from '../lib/api';
import type { RemoteRepo, Repository, PipelineDetail } from '../types';
import { StatusBadge } from '../components/StatusBadge';
import { EmptyState } from '../components/EmptyState';
import { Modal } from '../components/Modal';
import { shortSha } from '../lib/format';

export function RepositoriesPage() {
  const navigate = useNavigate();
  const [repos, setRepos] = useState<Repository[]>([]);
  const [remoteRepos, setRemoteRepos] = useState<RemoteRepo[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');
  const [notice, setNotice] = useState('');
  const [modalOpen, setModalOpen] = useState(false);

  // Connect form
  const [fullName, setFullName] = useState('');
  const [deployBranch, setDeployBranch] = useState('main');
  const [workflowFile, setWorkflowFile] = useState('autodeploy-ci.yml');
  const [deployUrl, setDeployUrl] = useState('');
  const [deployHookUrl, setDeployHookUrl] = useState('');
  const [registerWebhook, setRegisterWebhook] = useState(false);
  const [submitting, setSubmitting] = useState(false);
  const [actionRepoId, setActionRepoId] = useState<number | null>(null);

  const loadRepos = async () => {
    setLoading(true);
    setError('');
    try {
      const data = await api.get<Repository[]>('/repositories');
      setRepos(data);
    } catch (err) {
      setError(err instanceof ApiError ? err.message : 'Failed to load repositories.');
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    loadRepos();
  }, []);

  const openConnectModal = async () => {
    setModalOpen(true);
    try {
      const remote = await api.get<RemoteRepo[]>('/github/repos');
      setRemoteRepos(remote);
    } catch {
      setRemoteRepos([]);
    }
  };

  const handleConnect = async (e: React.FormEvent) => {
    e.preventDefault();
    setSubmitting(true);
    setError('');
    setNotice('');
    try {
      const created = await api.post<Repository>('/repositories', {
        full_name: fullName.trim(),
        deploy_branch: deployBranch.trim() || 'main',
        workflow_file: workflowFile.trim() || 'autodeploy-ci.yml',
        auto_deploy: true,
        register_webhook: registerWebhook,
        deploy_url: deployUrl.trim(),
        deploy_hook_url: deployHookUrl.trim(),
      });
      setRepos((prev) => [created, ...prev]);
      setModalOpen(false);
      setFullName('');
      setDeployUrl('');
      setDeployHookUrl('');
      setNotice(`Connected ${created.full_name} (deploy branch: ${created.deploy_branch}).`);
    } catch (err) {
      setError(err instanceof ApiError ? err.message : 'Failed to connect repository.');
    } finally {
      setSubmitting(false);
    }
  };

  const handleTrigger = async (repo: Repository) => {
    setActionRepoId(repo.id);
    setError('');
    try {
      const pipeline = await api.post<PipelineDetail>(`/repositories/${repo.id}/trigger`, {
        branch: repo.deploy_branch,
        dispatch_github_actions: true,
      });
      navigate(`/pipelines/${pipeline.id}`);
    } catch (err) {
      setError(err instanceof ApiError ? err.message : 'Failed to trigger pipeline.');
    } finally {
      setActionRepoId(null);
    }
  };

  const handleRegisterWebhook = async (repo: Repository) => {
    setActionRepoId(repo.id);
    setError('');
    setNotice('');
    try {
      const updated = await api.post<Repository>(`/repositories/${repo.id}/webhook`);
      setRepos((prev) => prev.map((r) => (r.id === updated.id ? updated : r)));
      setNotice(`GitHub webhook registered on ${updated.full_name}.`);
    } catch (err) {
      setError(err instanceof ApiError ? err.message : 'Webhook registration failed.');
    } finally {
      setActionRepoId(null);
    }
  };

  const handleDisconnect = async (repo: Repository) => {
    if (!window.confirm(`Disconnect ${repo.full_name}? Pipeline and deployment history for this repo will also be removed.`)) {
      return;
    }
    setActionRepoId(repo.id);
    setError('');
    try {
      await api.del(`/repositories/${repo.id}`);
      setRepos((prev) => prev.filter((r) => r.id !== repo.id));
      setNotice(`Disconnected ${repo.full_name}.`);
    } catch (err) {
      setError(err instanceof ApiError ? err.message : 'Failed to disconnect repository.');
    } finally {
      setActionRepoId(null);
    }
  };

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-4">
        <div>
          <h1 className="text-xl font-semibold tracking-tight text-zinc-100">Repositories</h1>
          <p className="mt-0.5 text-xs text-zinc-400">
            Connect GitHub repositories, configure deployment branches, and manage webhooks.
          </p>
        </div>
        <button
          type="button"
          onClick={openConnectModal}
          className="inline-flex items-center gap-1.5 rounded-md bg-zinc-100 px-3.5 py-1.5 text-xs font-medium text-zinc-950 transition-colors hover:bg-white"
        >
          <Plus className="h-3.5 w-3.5" />
          Connect Repository
        </button>
      </div>

      {error && (
        <div className="flex items-center gap-2 rounded-md border border-red-500/30 bg-red-500/10 px-4 py-3 text-xs text-red-400">
          <AlertCircle className="h-4 w-4 shrink-0" />
          {error}
        </div>
      )}

      {notice && (
        <div className="flex items-center gap-2 rounded-md border border-emerald-500/30 bg-emerald-500/10 px-4 py-3 text-xs text-emerald-400">
          <CheckCircle2 className="h-4 w-4 shrink-0" />
          {notice}
        </div>
      )}

      {loading ? (
        <div className="flex items-center justify-center py-16 text-zinc-500">
          <Loader2 className="h-5 w-5 animate-spin" />
        </div>
      ) : repos.length === 0 ? (
        <EmptyState
          icon={GitBranch}
          title="No repositories connected"
          description="Connect a GitHub repository to enable automated CI/CD pipelines on every push."
          action={
            <button
              type="button"
              onClick={openConnectModal}
              className="inline-flex items-center gap-1.5 rounded-md bg-zinc-100 px-3.5 py-1.5 text-xs font-medium text-zinc-950 hover:bg-white"
            >
              <Plus className="h-3.5 w-3.5" />
              Connect Repository
            </button>
          }
        />
      ) : (
        <div className="grid gap-4 md:grid-cols-2">
          {repos.map((repo) => (
            <div
              key={repo.id}
              className="flex flex-col justify-between rounded-lg border border-[#242429] bg-[#111113] p-5 transition-colors hover:border-[#32323a]"
            >
              <div>
                <div className="flex items-start justify-between gap-3">
                  <div className="min-w-0">
                    <a
                      href={repo.html_url}
                      target="_blank"
                      rel="noreferrer"
                      className="inline-flex items-center gap-1.5 text-sm font-medium text-zinc-100 hover:underline"
                    >
                      <span className="truncate">{repo.full_name}</span>
                      <ExternalLink className="h-3 w-3 shrink-0 text-zinc-500" />
                    </a>
                    {repo.description && (
                      <p className="mt-1 line-clamp-2 text-xs text-zinc-500">{repo.description}</p>
                    )}
                  </div>
                  <StatusBadge status={repo.deployment_status} />
                </div>

                <div className="mt-4 grid grid-cols-2 gap-3 rounded-md border border-[#1f1f24] bg-[#0a0a0b] p-3 text-xs">
                  <div>
                    <span className="text-[11px] text-zinc-500">Deploy branch</span>
                    <p className="mt-0.5 font-mono text-zinc-200">{repo.deploy_branch}</p>
                  </div>
                  <div>
                    <span className="text-[11px] text-zinc-500">Default branch</span>
                    <p className="mt-0.5 font-mono text-zinc-300">{repo.default_branch}</p>
                  </div>
                  <div className="col-span-2">
                    <span className="text-[11px] text-zinc-500">Last commit</span>
                    <p className="mt-0.5 truncate text-zinc-300">
                      <span className="font-mono text-zinc-400">
                        {shortSha(repo.last_commit_sha)}
                      </span>{' '}
                      {repo.last_commit_message || 'No commits recorded yet'}
                    </p>
                  </div>
                </div>
              </div>

              <div className="mt-4 flex flex-wrap items-center justify-between gap-2 border-t border-[#242429] pt-3">
                <div className="flex items-center gap-2 text-[11px]">
                  <span
                    className={`inline-flex items-center gap-1 rounded px-2 py-0.5 ${
                      repo.webhook_active
                        ? 'bg-emerald-500/10 text-emerald-400'
                        : 'bg-zinc-800 text-zinc-400'
                    }`}
                  >
                    <Webhook className="h-3 w-3" />
                    {repo.webhook_active ? 'Webhook active' : 'No webhook'}
                  </span>
                </div>

                <div className="flex items-center gap-1.5">
                  {!repo.webhook_active && (
                    <button
                      type="button"
                      disabled={actionRepoId === repo.id}
                      onClick={() => handleRegisterWebhook(repo)}
                      className="rounded-md border border-[#2b2b31] bg-[#161619] px-2.5 py-1 text-[11px] font-medium text-zinc-300 transition-colors hover:bg-zinc-800 disabled:opacity-50"
                    >
                      Add Webhook
                    </button>
                  )}
                  <button
                    type="button"
                    disabled={actionRepoId === repo.id}
                    onClick={() => handleTrigger(repo)}
                    className="inline-flex items-center gap-1 rounded-md bg-zinc-100 px-2.5 py-1 text-[11px] font-medium text-zinc-950 transition-colors hover:bg-white disabled:opacity-50"
                  >
                    {actionRepoId === repo.id ? (
                      <Loader2 className="h-3 w-3 animate-spin" />
                    ) : (
                      <Play className="h-3 w-3" />
                    )}
                    Run Pipeline
                  </button>
                  <button
                    type="button"
                    disabled={actionRepoId === repo.id}
                    onClick={() => handleDisconnect(repo)}
                    title="Disconnect repository"
                    className="rounded-md border border-[#2b2b31] p-1 text-zinc-500 transition-colors hover:border-red-500/40 hover:bg-red-500/10 hover:text-red-400 disabled:opacity-50"
                  >
                    <Trash2 className="h-3.5 w-3.5" />
                  </button>
                </div>
              </div>
            </div>
          ))}
        </div>
      )}

      <Modal
        open={modalOpen}
        onClose={() => setModalOpen(false)}
        title="Connect GitHub Repository"
        description="Select a repository from your connected GitHub account or enter owner/repo manually."
      >
        <form onSubmit={handleConnect} className="space-y-4">
          {remoteRepos.length > 0 && (
            <div>
              <label className="mb-1 block text-xs font-medium text-zinc-300">
                Choose from GitHub
              </label>
              <select
                value=""
                onChange={(e) => {
                  const chosen = remoteRepos.find((r) => r.full_name === e.target.value);
                  if (chosen) {
                    setFullName(chosen.full_name);
                    setDeployBranch(chosen.default_branch || 'main');
                  }
                }}
                className="w-full rounded-md border border-[#2b2b31] bg-[#0a0a0b] px-3 py-2 text-xs text-zinc-200 focus:border-zinc-500 focus:outline-none"
              >
                <option value="">Select a repository…</option>
                {remoteRepos.map((r) => (
                  <option key={r.id} value={r.full_name}>
                    {r.full_name} ({r.default_branch})
                  </option>
                ))}
              </select>
            </div>
          )}

          <div>
            <label className="mb-1 block text-xs font-medium text-zinc-300">
              Repository (owner/repo)
            </label>
            <input
              type="text"
              required
              value={fullName}
              onChange={(e) => setFullName(e.target.value)}
              placeholder="octocat/hello-world"
              className="w-full rounded-md border border-[#2b2b31] bg-[#0a0a0b] px-3 py-2 font-mono text-xs text-zinc-100 placeholder-zinc-600 focus:border-zinc-500 focus:outline-none"
            />
          </div>

          <div className="grid grid-cols-2 gap-3">
            <div>
              <label className="mb-1 block text-xs font-medium text-zinc-300">Deploy Branch</label>
              <input
                type="text"
                required
                value={deployBranch}
                onChange={(e) => setDeployBranch(e.target.value)}
                placeholder="main"
                className="w-full rounded-md border border-[#2b2b31] bg-[#0a0a0b] px-3 py-2 font-mono text-xs text-zinc-100 focus:border-zinc-500 focus:outline-none"
              />
            </div>
            <div>
              <label className="mb-1 block text-xs font-medium text-zinc-300">Workflow File</label>
              <input
                type="text"
                value={workflowFile}
                onChange={(e) => setWorkflowFile(e.target.value)}
                placeholder="autodeploy-ci.yml"
                className="w-full rounded-md border border-[#2b2b31] bg-[#0a0a0b] px-3 py-2 font-mono text-xs text-zinc-100 focus:border-zinc-500 focus:outline-none"
              />
            </div>
          </div>

          <div>
            <label className="mb-1 block text-xs font-medium text-zinc-300">
              Deployment URL (optional)
            </label>
            <input
              type="url"
              value={deployUrl}
              onChange={(e) => setDeployUrl(e.target.value)}
              placeholder="https://my-app.onrender.com"
              className="w-full rounded-md border border-[#2b2b31] bg-[#0a0a0b] px-3 py-2 text-xs text-zinc-100 placeholder-zinc-600 focus:border-zinc-500 focus:outline-none"
            />
          </div>

          <div>
            <label className="mb-1 block text-xs font-medium text-zinc-300">
              Deploy Hook URL Override (optional)
            </label>
            <input
              type="password"
              value={deployHookUrl}
              onChange={(e) => setDeployHookUrl(e.target.value)}
              placeholder="https://api.render.com/deploy/srv-..."
              className="w-full rounded-md border border-[#2b2b31] bg-[#0a0a0b] px-3 py-2 text-xs text-zinc-100 placeholder-zinc-600 focus:border-zinc-500 focus:outline-none"
            />
          </div>

          <label className="flex items-center gap-2 text-xs text-zinc-300">
            <input
              type="checkbox"
              checked={registerWebhook}
              onChange={(e) => setRegisterWebhook(e.target.checked)}
              className="rounded border-zinc-700 bg-zinc-900"
            />
            Automatically register GitHub push webhook (requires public URL & secret)
          </label>

          <div className="flex justify-end gap-2 pt-2">
            <button
              type="button"
              onClick={() => setModalOpen(false)}
              className="rounded-md border border-[#2b2b31] px-3.5 py-1.5 text-xs font-medium text-zinc-300 hover:bg-zinc-800"
            >
              Cancel
            </button>
            <button
              type="submit"
              disabled={submitting}
              className="inline-flex items-center gap-1.5 rounded-md bg-zinc-100 px-3.5 py-1.5 text-xs font-medium text-zinc-950 hover:bg-white disabled:opacity-60"
            >
              {submitting && <Loader2 className="h-3.5 w-3.5 animate-spin" />}
              Connect
            </button>
          </div>
        </form>
      </Modal>
    </div>
  );
}
