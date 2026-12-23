import { useEffect, useState } from 'react';
import {
  Github,
  KeyRound,
  CheckCircle2,
  XCircle,
  Loader2,
  AlertCircle,
  Copy,
  Check,
  Unlink,
} from 'lucide-react';
import { api, ApiError } from '../lib/api';
import type { AppSettings, GitHubAccount } from '../types';

export function SettingsPage() {
  const [settings, setSettings] = useState<AppSettings | null>(null);
  const [ghAccount, setGhAccount] = useState<GitHubAccount | null>(null);
  const [ghToken, setGhToken] = useState('');

  const [provider, setProvider] = useState('render');
  const [defaultUrl, setDefaultUrl] = useState('');
  const [deployHookUrl, setDeployHookUrl] = useState('');
  const [webhookSecret, setWebhookSecret] = useState('');
  const [autoDeploy, setAutoDeploy] = useState(true);

  const [loading, setLoading] = useState(true);
  const [saving, setSaving] = useState(false);
  const [connectingGh, setConnectingGh] = useState(false);
  const [copied, setCopied] = useState(false);
  const [error, setError] = useState('');
  const [notice, setNotice] = useState('');

  const loadAll = async () => {
    setLoading(true);
    setError('');
    try {
      const [s, gh] = await Promise.all([
        api.get<AppSettings>('/settings'),
        api.get<GitHubAccount | null>('/github/account'),
      ]);
      setSettings(s);
      setGhAccount(gh);
      setProvider(s.deploy_provider || 'render');
      setDefaultUrl(s.default_deploy_url || '');
      setAutoDeploy(s.auto_deploy_enabled);
    } catch (err) {
      setError(err instanceof ApiError ? err.message : 'Failed to load settings.');
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    loadAll();
  }, []);

  const handleConnectGitHub = async (e: React.FormEvent) => {
    e.preventDefault();
    setConnectingGh(true);
    setError('');
    setNotice('');
    try {
      const acct = await api.post<GitHubAccount>('/github/connect', {
        access_token: ghToken.trim(),
      });
      setGhAccount(acct);
      setGhToken('');
      setNotice(`Connected GitHub account @${acct.login}. Token is encrypted at rest.`);
      await loadAll();
    } catch (err) {
      setError(err instanceof ApiError ? err.message : 'Failed to connect GitHub account.');
    } finally {
      setConnectingGh(false);
    }
  };

  const handleDisconnectGitHub = async () => {
    setError('');
    setNotice('');
    try {
      await api.del('/github/disconnect');
      setGhAccount(null);
      setNotice('GitHub account disconnected.');
      await loadAll();
    } catch (err) {
      setError(err instanceof ApiError ? err.message : 'Failed to disconnect GitHub.');
    }
  };

  const handleSaveSettings = async (e: React.FormEvent) => {
    e.preventDefault();
    setSaving(true);
    setError('');
    setNotice('');
    try {
      const payload: Record<string, unknown> = {
        deploy_provider: provider,
        default_deploy_url: defaultUrl.trim(),
        auto_deploy_enabled: autoDeploy,
      };
      if (deployHookUrl.trim()) payload.deploy_hook_url = deployHookUrl.trim();
      if (webhookSecret.trim()) payload.webhook_secret = webhookSecret.trim();

      const updated = await api.patch<AppSettings>('/settings', payload);
      setSettings(updated);
      setDeployHookUrl('');
      setWebhookSecret('');
      setNotice('Deployment and webhook settings saved.');
    } catch (err) {
      setError(err instanceof ApiError ? err.message : 'Failed to save settings.');
    } finally {
      setSaving(false);
    }
  };

  const copyWebhookUrl = async () => {
    if (!settings?.webhook_endpoint) return;
    await navigator.clipboard.writeText(settings.webhook_endpoint);
    setCopied(true);
    setTimeout(() => setCopied(false), 1800);
  };

  if (loading && !settings) {
    return (
      <div className="flex justify-center py-20 text-zinc-500">
        <Loader2 className="h-5 w-5 animate-spin" />
      </div>
    );
  }

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-xl font-semibold tracking-tight text-zinc-100">Settings</h1>
        <p className="mt-0.5 text-xs text-zinc-400">
          Manage your GitHub credentials, webhook secret, and automated deployment configuration.
        </p>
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

      {/* GitHub Integration */}
      <div className="rounded-lg border border-[#242429] bg-[#111113] p-5">
        <div className="flex items-center gap-2.5">
          <Github className="h-4 w-4 text-zinc-300" />
          <h2 className="text-sm font-medium text-zinc-100">GitHub Integration</h2>
        </div>
        <p className="mt-1 text-xs text-zinc-400">
          Connect a GitHub Personal Access Token (scopes: <code className="font-mono text-zinc-300">repo</code>,{' '}
          <code className="font-mono text-zinc-300">admin:repo_hook</code>,{' '}
          <code className="font-mono text-zinc-300">workflow</code>). Tokens are encrypted server-side and never exposed to the frontend.
        </p>

        {ghAccount ? (
          <div className="mt-4 flex flex-wrap items-center justify-between gap-4 rounded-md border border-[#242429] bg-[#0a0a0b] p-4">
            <div className="flex items-center gap-3">
              {ghAccount.avatar_url && (
                <img
                  src={ghAccount.avatar_url}
                  alt={ghAccount.login}
                  className="h-9 w-9 rounded-full border border-zinc-700"
                />
              )}
              <div>
                <p className="text-xs font-medium text-zinc-100">@{ghAccount.login}</p>
                <p className="font-mono text-[11px] text-zinc-500">
                  Token: {ghAccount.token_preview}
                </p>
              </div>
            </div>
            <button
              type="button"
              onClick={handleDisconnectGitHub}
              className="inline-flex items-center gap-1.5 rounded-md border border-red-500/30 bg-red-500/10 px-3 py-1.5 text-xs font-medium text-red-400 hover:bg-red-500/20"
            >
              <Unlink className="h-3.5 w-3.5" />
              Disconnect
            </button>
          </div>
        ) : (
          <form onSubmit={handleConnectGitHub} className="mt-4 flex flex-wrap gap-2">
            <input
              type="password"
              required
              value={ghToken}
              onChange={(e) => setGhToken(e.target.value)}
              placeholder="ghp_xxxxxxxxxxxxxxxxxxxx"
              className="flex-1 min-w-[240px] rounded-md border border-[#2b2b31] bg-[#0a0a0b] px-3 py-2 font-mono text-xs text-zinc-100 placeholder-zinc-600 focus:border-zinc-500 focus:outline-none"
            />
            <button
              type="submit"
              disabled={connectingGh}
              className="inline-flex items-center gap-1.5 rounded-md bg-zinc-100 px-4 py-2 text-xs font-medium text-zinc-950 hover:bg-white disabled:opacity-60"
            >
              {connectingGh && <Loader2 className="h-3.5 w-3.5 animate-spin" />}
              Connect GitHub
            </button>
          </form>
        )}
      </div>

      {/* Deployment & Webhook Config */}
      <form
        onSubmit={handleSaveSettings}
        className="rounded-lg border border-[#242429] bg-[#111113] p-5 space-y-4"
      >
        <div className="flex items-center gap-2.5">
          <KeyRound className="h-4 w-4 text-zinc-300" />
          <h2 className="text-sm font-medium text-zinc-100">Deployment & Webhook Configuration</h2>
        </div>

        {settings?.webhook_endpoint && (
          <div>
            <label className="mb-1 block text-xs font-medium text-zinc-400">
              Webhook Callback URL
            </label>
            <div className="flex items-center gap-2">
              <input
                type="text"
                readOnly
                value={settings.webhook_endpoint}
                className="flex-1 rounded-md border border-[#242429] bg-[#0a0a0b] px-3 py-2 font-mono text-xs text-zinc-300"
              />
              <button
                type="button"
                onClick={copyWebhookUrl}
                className="inline-flex items-center gap-1.5 rounded-md border border-[#2b2b31] bg-[#161619] px-3 py-2 text-xs text-zinc-300 hover:bg-zinc-800"
              >
                {copied ? <Check className="h-3.5 w-3.5 text-emerald-400" /> : <Copy className="h-3.5 w-3.5" />}
                {copied ? 'Copied' : 'Copy'}
              </button>
            </div>
          </div>
        )}

        <div className="grid gap-4 sm:grid-cols-2">
          <div>
            <label className="mb-1 block text-xs font-medium text-zinc-300">Deploy Provider</label>
            <select
              value={provider}
              onChange={(e) => setProvider(e.target.value)}
              className="w-full rounded-md border border-[#2b2b31] bg-[#0a0a0b] px-3 py-2 text-xs text-zinc-200 focus:border-zinc-500 focus:outline-none"
            >
              <option value="render">Render</option>
              <option value="railway">Railway</option>
              <option value="fly">Fly.io</option>
              <option value="docker-host">Custom Docker Host</option>
            </select>
          </div>
          <div>
            <label className="mb-1 block text-xs font-medium text-zinc-300">
              Default Deployment URL
            </label>
            <input
              type="url"
              value={defaultUrl}
              onChange={(e) => setDefaultUrl(e.target.value)}
              placeholder="https://autodeploy-app.onrender.com"
              className="w-full rounded-md border border-[#2b2b31] bg-[#0a0a0b] px-3 py-2 text-xs text-zinc-100 placeholder-zinc-600 focus:border-zinc-500 focus:outline-none"
            />
          </div>
        </div>

        <div className="grid gap-4 sm:grid-cols-2">
          <div>
            <label className="mb-1 block text-xs font-medium text-zinc-300">
              Deploy Hook URL{' '}
              {settings?.has_deploy_hook && (
                <span className="ml-1 text-[10px] text-emerald-400">(configured)</span>
              )}
            </label>
            <input
              type="password"
              value={deployHookUrl}
              onChange={(e) => setDeployHookUrl(e.target.value)}
              placeholder="Leave blank to keep existing"
              className="w-full rounded-md border border-[#2b2b31] bg-[#0a0a0b] px-3 py-2 font-mono text-xs text-zinc-100 placeholder-zinc-600 focus:border-zinc-500 focus:outline-none"
            />
          </div>
          <div>
            <label className="mb-1 block text-xs font-medium text-zinc-300">
              GitHub Webhook Secret{' '}
              {settings?.has_webhook_secret && (
                <span className="ml-1 text-[10px] text-emerald-400">(configured)</span>
              )}
            </label>
            <input
              type="password"
              value={webhookSecret}
              onChange={(e) => setWebhookSecret(e.target.value)}
              placeholder="Leave blank to keep existing"
              className="w-full rounded-md border border-[#2b2b31] bg-[#0a0a0b] px-3 py-2 font-mono text-xs text-zinc-100 placeholder-zinc-600 focus:border-zinc-500 focus:outline-none"
            />
          </div>
        </div>

        <label className="flex items-center gap-2 text-xs text-zinc-300">
          <input
            type="checkbox"
            checked={autoDeploy}
            onChange={(e) => setAutoDeploy(e.target.checked)}
            className="rounded border-zinc-700 bg-zinc-900"
          />
          Automatically trigger deployment when CI pipeline succeeds
        </label>

        <div className="flex justify-end">
          <button
            type="submit"
            disabled={saving}
            className="inline-flex items-center gap-1.5 rounded-md bg-zinc-100 px-4 py-2 text-xs font-medium text-zinc-950 hover:bg-white disabled:opacity-60"
          >
            {saving && <Loader2 className="h-3.5 w-3.5 animate-spin" />}
            Save Configuration
          </button>
        </div>
      </form>

      {/* Environment Variable Status */}
      {settings && (
        <div className="rounded-lg border border-[#242429] bg-[#111113] p-5">
          <h2 className="text-sm font-medium text-zinc-100">Environment Readiness</h2>
          <p className="mt-1 text-xs text-zinc-400">
            Variables required for full external webhook and cloud deployment automation.
          </p>
          <div className="mt-4 divide-y divide-[#242429] rounded-md border border-[#242429] bg-[#0a0a0b]">
            {settings.required_env_vars.map((item) => (
              <div key={item.key} className="flex items-start justify-between gap-4 px-4 py-3">
                <div>
                  <div className="flex items-center gap-2">
                    <code className="font-mono text-xs text-zinc-200">{item.key}</code>
                    {item.required && (
                      <span className="rounded bg-zinc-800 px-1.5 py-0.5 text-[10px] text-zinc-400">
                        Required
                      </span>
                    )}
                  </div>
                  <p className="mt-0.5 text-[11px] text-zinc-500">{item.purpose}</p>
                </div>
                {item.configured ? (
                  <span className="inline-flex shrink-0 items-center gap-1 text-[11px] text-emerald-400">
                    <CheckCircle2 className="h-3.5 w-3.5" />
                    Ready
                  </span>
                ) : (
                  <span className="inline-flex shrink-0 items-center gap-1 text-[11px] text-zinc-500">
                    <XCircle className="h-3.5 w-3.5" />
                    Not set
                  </span>
                )}
              </div>
            ))}
          </div>
        </div>
      )}
    </div>
  );
}
