const SEVERITY_STYLES = {
  CRITICAL: 'bg-rose-500/15 text-rose-300 border-rose-500/35',
  HIGH: 'bg-orange-500/15 text-orange-300 border-orange-500/35',
  MEDIUM: 'bg-amber-500/15 text-amber-300 border-amber-500/35',
  LOW: 'bg-sky-500/15 text-sky-300 border-sky-500/35',
  INFO: 'bg-slate-700/40 text-slate-300 border-slate-600/50',
};

export default function SeverityBadge({ severity }) {
  const normalized = (severity || 'INFO').toUpperCase();
  const style = SEVERITY_STYLES[normalized] || SEVERITY_STYLES.INFO;
  return (
    <span
      className={`inline-flex items-center px-2.5 py-0.5 rounded-full text-xs font-semibold tracking-wide border ${style}`}
    >
      {normalized}
    </span>
  );
}
