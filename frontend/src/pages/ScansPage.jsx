import { useCallback, useEffect, useState } from 'react';
import { Link } from 'react-router-dom';
import { Radar, RefreshCw, ArrowRight } from 'lucide-react';
import { extractApiError, scansApi } from '../api/client';
import { AlertBanner, EmptyState, LoadingSpinner } from '../components/Feedback';
import StatusBadge from '../components/StatusBadge';
import { formatDateTime } from '../utils/formatters';

export default function ScansPage() {
  const [scans, setScans] = useState([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');

  const loadScans = useCallback(async () => {
    setLoading(true);
    setError('');
    try {
      const data = await scansApi.list();
      setScans(Array.isArray(data) ? data : []);
    } catch (err) {
      setError(extractApiError(err, 'Failed to load security scans.'));
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    loadScans();
  }, [loadScans]);

  useEffect(() => {
    const hasActive = scans.some((s) => ['PENDING', 'QUEUED', 'RUNNING'].includes(s.status));
    if (!hasActive) return undefined;
    const timer = setInterval(loadScans, 4000);
    return () => clearInterval(timer);
  }, [scans, loadScans]);

  return (
    <div className="space-y-6">
      <div className="flex flex-col sm:flex-row sm:items-center sm:justify-between gap-4">
        <div>
          <h1 className="text-2xl font-bold text-white tracking-tight">Security Scans</h1>
          <p className="text-sm text-slate-400 mt-1">
            Monitor scan execution progress, scanner outcomes, and errors across projects.
          </p>
        </div>
        <div className="flex items-center gap-3">
          <button
            type="button"
            onClick={loadScans}
            className="inline-flex items-center gap-2 rounded-lg border border-slate-700 bg-slate-900 hover:bg-slate-800 px-3.5 py-2 text-sm text-slate-200 transition-colors"
          >
            <RefreshCw className="w-4 h-4" />
            <span>Refresh</span>
          </button>
          <Link
            to="/projects"
            className="inline-flex items-center gap-2 rounded-lg bg-cyan-500 hover:bg-cyan-400 px-4 py-2 text-sm font-semibold text-slate-950 transition-colors"
          >
            <span>Start New Scan</span>
            <ArrowRight className="w-4 h-4" />
          </Link>
        </div>
      </div>

      {error && <AlertBanner type="error" title="Unable to load scans" message={error} />}

      {loading ? (
        <LoadingSpinner label="Loading security scans..." />
      ) : !error && scans.length === 0 ? (
        <EmptyState
          icon={Radar}
          title="No security scans recorded yet"
          description="Select a registered GitHub project and click 'Start Security Scan' to execute Semgrep, Trivy, and Gitleaks."
          action={
            <Link
              to="/projects"
              className="inline-flex items-center gap-2 rounded-lg bg-cyan-500 hover:bg-cyan-400 px-4 py-2 text-sm font-semibold text-slate-950"
            >
              <span>Go to Projects</span>
              <ArrowRight className="w-4 h-4" />
            </Link>
          }
        />
      ) : (
        <div className="rounded-xl border border-slate-800 bg-slate-900/70 overflow-x-auto">
          <table className="w-full text-left text-sm">
            <thead className="bg-slate-950/60 text-xs uppercase text-slate-400 border-b border-slate-800">
              <tr>
                <th className="px-5 py-3 font-medium">Scan ID</th>
                <th className="px-5 py-3 font-medium">Project</th>
                <th className="px-5 py-3 font-medium">Status</th>
                <th className="px-5 py-3 font-medium">Progress</th>
                <th className="px-5 py-3 font-medium">Findings</th>
                <th className="px-5 py-3 font-medium">Duration</th>
                <th className="px-5 py-3 font-medium">Started</th>
                <th className="px-5 py-3 font-medium text-right">Details</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-800">
              {scans.map((scan) => {
                const progress = typeof scan.progress === 'number' ? scan.progress : null;
                return (
                  <tr key={scan.id} className="hover:bg-slate-800/40 transition-colors">
                    <td className="px-5 py-3.5 font-mono text-xs text-slate-300">
                      {String(scan.id).slice(0, 8)}
                    </td>
                    <td className="px-5 py-3.5 font-medium text-white">
                      {scan.project_name || `Project #${scan.project_id}`}
                    </td>
                    <td className="px-5 py-3.5">
                      <StatusBadge status={scan.status} />
                    </td>
                    <td className="px-5 py-3.5 w-40">
                      {progress !== null ? (
                        <div className="flex items-center gap-2">
                          <div className="flex-1 h-1.5 rounded-full bg-slate-800 overflow-hidden">
                            <div
                              className="h-full bg-cyan-400 transition-all"
                              style={{ width: `${Math.min(100, Math.max(0, progress))}%` }}
                            />
                          </div>
                          <span className="text-xs text-slate-400 tabular-nums">{progress}%</span>
                        </div>
                      ) : (
                        <span className="text-xs text-slate-500">—</span>
                      )}
                    </td>
                    <td className="px-5 py-3.5 tabular-nums text-slate-300">
                      {scan.findings_count ?? 0}
                    </td>
                    <td className="px-5 py-3.5 text-xs text-slate-400">
                      {scan.duration_seconds !== null && scan.duration_seconds !== undefined
                        ? `${Number(scan.duration_seconds).toFixed(1)}s`
                        : '—'}
                    </td>
                    <td className="px-5 py-3.5 text-xs text-slate-400">
                      {formatDateTime(scan.started_at || scan.created_at)}
                    </td>
                    <td className="px-5 py-3.5 text-right">
                      <Link
                        to={`/scans/${scan.id}`}
                        className="text-xs font-medium text-cyan-400 hover:text-cyan-300"
                      >
                        Inspect Scan →
                      </Link>
                    </td>
                  </tr>
                );
              })}
            </tbody>
          </table>
        </div>
      )}
    </div>
  );
}
