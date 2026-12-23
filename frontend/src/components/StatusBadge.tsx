import {
  CheckCircle2,
  XCircle,
  Loader2,
  Clock,
  Slash,
  ShieldAlert,
} from 'lucide-react';

interface StatusBadgeProps {
  status: string;
  size?: 'sm' | 'md';
}

const STATUS_CONFIG: Record<
  string,
  { label: string; classes: string; icon: React.ComponentType<{ className?: string }> }
> = {
  success: {
    label: 'Success',
    classes: 'text-emerald-400 bg-emerald-500/10 border-emerald-500/20',
    icon: CheckCircle2,
  },
  failed: {
    label: 'Failed',
    classes: 'text-red-400 bg-red-500/10 border-red-500/20',
    icon: XCircle,
  },
  running: {
    label: 'Running',
    classes: 'text-amber-400 bg-amber-500/10 border-amber-500/20',
    icon: Loader2,
  },
  deploying: {
    label: 'Deploying',
    classes: 'text-amber-400 bg-amber-500/10 border-amber-500/20',
    icon: Loader2,
  },
  queued: {
    label: 'Queued',
    classes: 'text-blue-400 bg-blue-500/10 border-blue-500/20',
    icon: Clock,
  },
  pending: {
    label: 'Pending',
    classes: 'text-zinc-400 bg-zinc-500/10 border-zinc-500/20',
    icon: Clock,
  },
  blocked: {
    label: 'Blocked',
    classes: 'text-red-400 bg-red-500/10 border-red-500/20',
    icon: ShieldAlert,
  },
  skipped: {
    label: 'Skipped',
    classes: 'text-zinc-400 bg-zinc-500/10 border-zinc-700/60',
    icon: Slash,
  },
  cancelled: {
    label: 'Cancelled',
    classes: 'text-zinc-400 bg-zinc-500/10 border-zinc-700/60',
    icon: Slash,
  },
  idle: {
    label: 'Idle',
    classes: 'text-zinc-400 bg-zinc-800/60 border-zinc-700/50',
    icon: Clock,
  },
};

export function StatusBadge({ status, size = 'sm' }: StatusBadgeProps) {
  const key = (status || 'idle').toLowerCase();
  const cfg = STATUS_CONFIG[key] || {
    label: status || 'Unknown',
    classes: 'text-zinc-400 bg-zinc-800/60 border-zinc-700/50',
    icon: Clock,
  };
  const Icon = cfg.icon;
  const spinning = key === 'running' || key === 'deploying';

  return (
    <span
      className={`inline-flex items-center gap-1.5 rounded-full border font-medium whitespace-nowrap ${
        cfg.classes
      } ${size === 'sm' ? 'px-2 py-0.5 text-[11px]' : 'px-2.5 py-1 text-xs'}`}
    >
      <Icon className={`${size === 'sm' ? 'h-3 w-3' : 'h-3.5 w-3.5'} ${spinning ? 'animate-spin' : ''}`} />
      {cfg.label}
    </span>
  );
}
