import { useCallback, useEffect, useState } from 'react';
import { Link, useParams } from 'react-router-dom';
import { ArrowLeft, RefreshCw, ShieldAlert, AlertTriangle } from 'lucide-react';
import { extractApiError, scansApi } from '../api/client';
import { AlertBanner, EmptyState, LoadingSpinner } from '../components/Feedback';
import SeverityBadge from '../components/SeverityBadge';
import StatusBadge from '../components/StatusBadge';
import { formatDateTime } from '../utils/formatters';

export default function ScanDetailPage() {
  const { scanId } = useParams();

  const [scan, setScan] = useState(null);
  const [findings, setFindings] = useState([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');

  const loadScanDetails = useCallback(async () => {
    setError('');
    try {
      const [scanData, findingsData] = await Promise.all([
        scansApi.get(scanId),
        scansApi.getFindings(scanId),
      ]);
      setScan(scanData);
      setFindings(Array.isArray(findingsData) ? findingsData : []);
    } catch (err) {
      setError(extractApiError(err, 'Failed to load scan details.'));
    } finally {
      setLoading(false);
    }
  }, [scanId]);

  useEffect(() => {
    setLoading(true);
    loadScanDetails();
  }, [loadScanDetails]);

  useEffect(() => {
    if (!scan || !['PENDING', 'QUEUED', 'RUNNING'].includes(scan.status)) {
      return undefined;
    }
    const timer = setInterval(loadScanDetails, 3500);
    return () => clearInterval(timer);
  }, [scan, loadScanDetails]);

  if (loading) return <LoadingSpinner label="Loading security scan details..." />;

  const scannerResults = scan?.scanner_summary || {};
  const scannerEntries = Object.entries(scannerResults);
  const progress = typeof scan?.progress === 'number' ? scan.progress : null;
  const severityCounts = findings.reduce((counts, finding) => {
    const severity = (finding.severity || 'INFO').toUpperCase();
    counts[severity] = (counts[severity] || 0) + 1;
    return counts;
  }, {});

  return (
    <div className="space-y-6">
      <div className="flex items-center justify-between gap-4">
        <Link
          to="/scans"
          className="inline-flex items-center gap-2 text-sm text-slate-400 hover:text-white transition-colors"
        >
          <ArrowLeft className="w-4 h-4" />
          <span>Back to Security Scans</span>
        </Link>
        <button
          type="button"
          onClick={loadScanDetails}
          className="inline-flex items-center gap-2 rounded-lg border border-slate-700 bg-slate-900 hover:bg-slate-800 px-3.5 py-2 text-sm text-slate-200"
        >
          <RefreshCw className="w-4 h-4" />
          <span>Refresh</span>
        </button>
      </div>

      {error && <AlertBanner type="error" title="Unable to load scan" message={error} />}

      {scan && (
        <>
          <div className="rounded-xl border border-slate-800 bg-slate-900/70 p-6 space-y-4">
            <div className="flex flex-col sm:flex-row sm:items-center sm:justify-between gap-3">
              <div>
                <p className="text-xs font-mono text-slate-400">Scan #{scan.id}</p>
                <h1 className="text-2xl font-bold text-white mt-0.5">
                  {scan.project_name || `Project #${scan.project_id}`}
                </h1>
              </div>
              <StatusBadge status={scan.status} />
            </div>

            {progress !== null && (
              <div className="space-y-1.5">
                <div className="flex items-center justify-between text-xs text-slate-400">
                  <span>Execution Progress</span>
                  <span className="tabular-nums">{progress}%</span>
                </div>
                <div className="h-2 rounded-full bg-slate-800 overflow-hidden">
                  <div
                    className={`h-full transition-all ${
                      scan.status === 'FAILED' ? 'bg-rose-500' : 'bg-cyan-400'
                    }`}
                    style={{ width: `${Math.min(100, Math.max(0, progress))}%` }}
                  />
                </div>
              </div>
            )}

            <div className="grid grid-cols-1 sm:grid-cols-4 gap-4 pt-2 border-t border-slate-800 text-sm">
              <div>
                <p className="text-xs text-slate-400">Started At</p>
                <p className="text-slate-200 mt-0.5">{formatDateTime(scan.started_at || scan.created_at)}</p>
              </div>
              <div>
                <p className="text-xs text-slate-400">Completed At</p>
                <p className="text-slate-200 mt-0.5">{formatDateTime(scan.completed_at)}</p>
              </div>
              <div>
                <p className="text-xs text-slate-400">Total Findings</p>
                <p className="text-slate-200 mt-0.5 font-semibold tabular-nums">{findings.length}</p>
              </div>
              <div>
                <p className="text-xs text-slate-400">Duration</p>
                <p className="text-slate-200 mt-0.5">
                  {scan.duration_seconds !== null && scan.duration_seconds !== undefined
                    ? `${Number(scan.duration_seconds).toFixed(1)}s`
                    : '—'}
                </p>
              </div>
            </div>

            {findings.length > 0 && (
              <div className="flex flex-wrap gap-2" aria-label="Severity distribution">
                {['CRITICAL', 'HIGH', 'MEDIUM', 'LOW', 'INFO'].map((severity) => (
                  <div
                    key={severity}
                    className="rounded-lg border border-slate-800 bg-slate-900/70 px-3 py-2 text-xs text-slate-300"
                  >
                    {severity}:{' '}
                    <span className="font-semibold text-white">{severityCounts[severity] || 0}</span>
                  </div>
                ))}
              </div>
            )}

            {scan.error_message && (
              <AlertBanner
                type="error"
                title="Scan execution error"
                message={scan.error_message}
              />
            )}
          </div>

          {/* Per-scanner execution summary */}
          <div className="space-y-3">
            <h2 className="text-lg font-semibold text-white">Scanner Execution Results</h2>
            {scannerEntries.length === 0 ? (
              <p className="text-sm text-slate-400">
                Per-scanner telemetry will appear as each scanner finishes.
              </p>
            ) : (
              <div className="grid grid-cols-1 md:grid-cols-2 xl:grid-cols-4 gap-4">
                {scannerEntries.map(([scannerName, details]) => (
                  <div
                    key={scannerName}
                    className="rounded-xl border border-slate-800 bg-slate-900/70 p-4 space-y-2"
                  >
                    <div className="flex items-center justify-between">
                      <span className="font-semibold text-white capitalize">{scannerName}</span>
                      <StatusBadge status={details?.status || 'UNKNOWN'} />
                    </div>
                    <p className="text-xs text-slate-400">
                      Findings:{' '}
                      <span className="text-slate-200 font-semibold tabular-nums">
                        {details?.findings_count ?? 0}
                      </span>
                    </p>
                    {details?.duration_seconds !== undefined && (
                      <p className="text-xs text-slate-400">
                        Duration: {Number(details.duration_seconds).toFixed(1)}s
                      </p>
                    )}
                    {details?.error && (
                      <div className="flex items-start gap-1.5 text-xs text-rose-300 bg-rose-950/40 border border-rose-500/30 rounded p-2">
                        <AlertTriangle className="w-3.5 h-3.5 shrink-0 mt-0.5" />
                        <span className="break-words">{details.error}</span>
                      </div>
                    )}
                  </div>
                ))}
              </div>
            )}
          </div>

          {/* Scan Findings */}
          <div className="space-y-3">
            <h2 className="text-lg font-semibold text-white">Discovered Findings ({findings.length})</h2>
            {findings.length === 0 ? (
              <EmptyState
                icon={ShieldAlert}
                title="No findings reported for this scan"
                description={
                  ['PENDING', 'QUEUED', 'RUNNING'].includes(scan.status)
                    ? 'Scan is currently running. Findings will populate automatically once scanners complete.'
                    : 'No vulnerabilities or secrets were reported by the configured scanners.'
                }
              />
            ) : (
              <div className="rounded-xl border border-slate-800 bg-slate-900/70 overflow-x-auto">
                <table className="w-full text-left text-sm">
                  <thead className="bg-slate-950/60 text-xs uppercase text-slate-400 border-b border-slate-800">
                    <tr>
                      <th className="px-5 py-3 font-medium">Title</th>
                      <th className="px-5 py-3 font-medium">Severity</th>
                      <th className="px-5 py-3 font-medium">Scanner</th>
                      <th className="px-5 py-3 font-medium">File / Dependency</th>
                      <th className="px-5 py-3 font-medium">Status</th>
                      <th className="px-5 py-3 font-medium text-right">Details</th>
                    </tr>
                  </thead>
                  <tbody className="divide-y divide-slate-800">
                    {findings.map((finding) => (
                      <tr key={finding.id} className="hover:bg-slate-800/40">
                        <td className="px-5 py-3 font-medium text-white">
                          {finding.title}
                          {finding.cve_id && (
                            <span className="ml-2 font-mono text-xs text-indigo-300">
                              {finding.cve_id}
                            </span>
                          )}
                          {finding.description && (
                            <p className="mt-1 max-w-xl text-xs font-normal text-slate-400 line-clamp-2">
                              {finding.description}
                            </p>
                          )}
                        </td>
                        <td className="px-5 py-3">
                          <SeverityBadge severity={finding.severity} />
                        </td>
                        <td className="px-5 py-3 text-slate-300">{finding.scanner}</td>
                        <td className="px-5 py-3 font-mono text-xs text-slate-400">
                          {finding.file_path || finding.dependency || '—'}
                        </td>
                        <td className="px-5 py-3">
                          <StatusBadge status={finding.status} />
                        </td>
                        <td className="px-5 py-3 text-right">
                          <Link
                            to={`/findings/${finding.id}`}
                            className="text-xs font-medium text-cyan-400 hover:text-cyan-300"
                          >
                            Inspect →
                          </Link>
                        </td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            )}
          </div>
        </>
      )}
    </div>
  );
}
