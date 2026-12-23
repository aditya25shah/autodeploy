import type { LucideIcon } from 'lucide-react';

interface StatCardProps {
  label: string;
  value: string | number;
  sublabel?: string;
  icon: LucideIcon;
  tone?: 'default' | 'success' | 'danger' | 'warning';
}

export function StatCard({ label, value, sublabel, icon: Icon, tone = 'default' }: StatCardProps) {
  const iconColor =
    tone === 'success'
      ? 'text-emerald-400'
      : tone === 'danger'
        ? 'text-red-400'
        : tone === 'warning'
          ? 'text-amber-400'
          : 'text-zinc-400';

  return (
    <div className="rounded-lg border border-[#242429] bg-[#111113] p-4 transition-colors hover:border-[#32323a]">
      <div className="flex items-center justify-between">
        <span className="text-xs font-medium text-zinc-400">{label}</span>
        <Icon className={`h-4 w-4 ${iconColor}`} />
      </div>
      <div className="mt-2.5 flex items-baseline gap-2">
        <span className="text-2xl font-semibold tracking-tight text-zinc-100 tabular-nums">
          {value}
        </span>
      </div>
      {sublabel && <p className="mt-1 text-xs text-zinc-500">{sublabel}</p>}
    </div>
  );
}
