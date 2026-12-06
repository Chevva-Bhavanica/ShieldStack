import { AlertTriangle, CheckCircle2, Info } from 'lucide-react';

export function LoadingSpinner({ label = 'Loading...' }) {
  return (
    <div className="flex flex-col items-center justify-center py-12 text-slate-400 gap-3">
      <div className="w-7 h-7 rounded-full border-2 border-slate-700 border-t-cyan-400 animate-spin" />
      <p className="text-sm">{label}</p>
    </div>
  );
}

export function AlertBanner({ type = 'error', title, message, action }) {
  const isError = type === 'error';
  const isSuccess = type === 'success';
  const styles = isError
    ? 'border-rose-500/35 bg-rose-950/30 text-rose-200'
    : isSuccess
      ? 'border-emerald-500/35 bg-emerald-950/30 text-emerald-200'
      : 'border-cyan-500/35 bg-cyan-950/30 text-cyan-200';
  const Icon = isError ? AlertTriangle : isSuccess ? CheckCircle2 : Info;

  return (
    <div className={`rounded-lg border p-4 flex items-start justify-between gap-4 ${styles}`}>
      <div className="flex items-start gap-3">
        <Icon className="w-5 h-5 mt-0.5 shrink-0" />
        <div>
          {title && <h3 className="text-sm font-semibold mb-0.5">{title}</h3>}
          <p className="text-sm opacity-90 leading-relaxed">{message}</p>
        </div>
      </div>
      {action && <div className="shrink-0">{action}</div>}
    </div>
  );
}

export function EmptyState({ icon: Icon, title, description, action }) {
  return (
    <div className="rounded-xl border border-dashed border-slate-800 bg-slate-900/40 p-10 text-center flex flex-col items-center">
      {Icon && (
        <div className="w-11 h-11 rounded-lg bg-slate-800/80 border border-slate-700 flex items-center justify-center text-slate-400 mb-3">
          <Icon className="w-5 h-5" />
        </div>
      )}
      <h3 className="text-base font-medium text-slate-200">{title}</h3>
      <p className="text-sm text-slate-400 max-w-md mt-1 leading-relaxed">{description}</p>
      {action && <div className="mt-5">{action}</div>}
    </div>
  );
}

export function StatCard({ label, value, icon: Icon, accent = 'text-cyan-400', sublabel }) {
  return (
    <div className="rounded-xl border border-slate-800 bg-slate-900/70 p-5 flex items-start justify-between gap-4">
      <div>
        <p className="text-xs font-medium uppercase tracking-wider text-slate-400">{label}</p>
        <p className="text-2xl font-bold text-white mt-2 tabular-nums">{value}</p>
        {sublabel && <p className="text-xs text-slate-500 mt-1">{sublabel}</p>}
      </div>
      {Icon && (
        <div className={`p-2.5 rounded-lg bg-slate-800/80 border border-slate-700/70 ${accent}`}>
          <Icon className="w-5 h-5" />
        </div>
      )}
    </div>
  );
}
