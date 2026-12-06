const STATUS_STYLES = {
  COMPLETED: 'bg-emerald-500/15 text-emerald-300 border-emerald-500/35',
  COMPLETED_WITH_ERRORS: 'bg-amber-500/15 text-amber-300 border-amber-500/35',
  RUNNING: 'bg-cyan-500/15 text-cyan-300 border-cyan-500/35',
  PENDING: 'bg-slate-700/40 text-slate-300 border-slate-600/50',
  QUEUED: 'bg-slate-700/40 text-slate-300 border-slate-600/50',
  FAILED: 'bg-rose-500/15 text-rose-300 border-rose-500/35',
  OPEN: 'bg-rose-500/15 text-rose-300 border-rose-500/35',
  RESOLVED: 'bg-emerald-500/15 text-emerald-300 border-emerald-500/35',
  IGNORED: 'bg-slate-700/40 text-slate-300 border-slate-600/50',
  SKIPPED: 'bg-slate-700/40 text-slate-300 border-slate-600/50',
};

export default function StatusBadge({ status }) {
  const normalized = (status || 'UNKNOWN').toUpperCase();
  const style = STATUS_STYLES[normalized] || 'bg-slate-700/40 text-slate-300 border-slate-600/50';
  return (
    <span
      className={`inline-flex items-center px-2.5 py-0.5 rounded-full text-xs font-medium border ${style}`}
    >
      {normalized.replace(/_/g, ' ')}
    </span>
  );
}
