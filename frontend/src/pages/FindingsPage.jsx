import { useCallback, useEffect, useState } from 'react';
import { Link } from 'react-router-dom';
import { ShieldAlert, Search, Filter } from 'lucide-react';
import { extractApiError, findingsApi } from '../api/client';
import { AlertBanner, EmptyState, LoadingSpinner } from '../components/Feedback';
import SeverityBadge from '../components/SeverityBadge';
import StatusBadge from '../components/StatusBadge';
import { formatDateTime } from '../utils/formatters';

const SEVERITIES = ['ALL', 'CRITICAL', 'HIGH', 'MEDIUM', 'LOW', 'INFO'];
const SCANNERS = ['ALL', 'Semgrep', 'Trivy', 'Gitleaks', 'Checkov'];

export default function FindingsPage() {
  const [findings, setFindings] = useState([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');

  const [severityFilter, setSeverityFilter] = useState('ALL');
  const [scannerFilter, setScannerFilter] = useState('ALL');
  const [searchQuery, setSearchQuery] = useState('');

  const loadFindings = useCallback(async () => {
    setLoading(true);
    setError('');
    try {
      const params = {};
      if (severityFilter !== 'ALL') params.severity = severityFilter;
      if (scannerFilter !== 'ALL') params.scanner = scannerFilter;
      const data = await findingsApi.list(params);
      setFindings(Array.isArray(data) ? data : []);
    } catch (err) {
      setError(extractApiError(err, 'Failed to load security findings.'));
    } finally {
      setLoading(false);
    }
  }, [severityFilter, scannerFilter]);

  useEffect(() => {
    loadFindings();
  }, [loadFindings]);

  const visibleFindings = findings.filter((item) => {
    if (severityFilter !== 'ALL' && (item.severity || '').toUpperCase() !== severityFilter) {
      return false;
    }
    if (scannerFilter !== 'ALL' && (item.scanner || '').toLowerCase() !== scannerFilter.toLowerCase()) {
      return false;
    }
    const q = searchQuery.trim().toLowerCase();
    if (!q) return true;
    return (
      item.title?.toLowerCase().includes(q) ||
      item.file_path?.toLowerCase().includes(q) ||
      item.dependency?.toLowerCase().includes(q) ||
      String(item.id).toLowerCase().includes(q)
    );
  });

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-2xl font-bold text-white tracking-tight">Security Findings</h1>
        <p className="text-sm text-slate-400 mt-1">
          Normalized vulnerabilities, insecure code patterns, and exposed secrets across scans.
        </p>
      </div>

      {/* Filters Toolbar */}
      <div className="rounded-xl border border-slate-800 bg-slate-900/70 p-4 flex flex-col md:flex-row gap-3 items-stretch md:items-center justify-between">
        <div className="relative flex-1 max-w-md">
          <Search className="w-4 h-4 text-slate-500 absolute left-3 top-1/2 -translate-y-1/2" />
          <input
            type="text"
            value={searchQuery}
            onChange={(e) => setSearchQuery(e.target.value)}
            placeholder="Search by title, file path, dependency, or ID..."
            className="w-full rounded-lg border border-slate-700 bg-slate-950 pl-9 pr-3 py-2 text-sm text-white placeholder-slate-500 focus:outline-none focus:border-cyan-500"
          />
        </div>

        <div className="flex flex-wrap items-center gap-3">
          <div className="flex items-center gap-2">
            <Filter className="w-4 h-4 text-slate-400" />
            <label htmlFor="severity-filter" className="text-xs text-slate-400">
              Severity:
            </label>
            <select
              id="severity-filter"
              value={severityFilter}
              onChange={(e) => setSeverityFilter(e.target.value)}
              className="rounded-lg border border-slate-700 bg-slate-950 px-3 py-1.5 text-sm text-slate-200 focus:outline-none focus:border-cyan-500"
            >
              {SEVERITIES.map((sev) => (
                <option key={sev} value={sev}>
                  {sev === 'ALL' ? 'All Severities' : sev}
                </option>
              ))}
            </select>
          </div>

          <div className="flex items-center gap-2">
            <label htmlFor="scanner-filter" className="text-xs text-slate-400">
              Scanner:
            </label>
            <select
              id="scanner-filter"
              value={scannerFilter}
              onChange={(e) => setScannerFilter(e.target.value)}
              className="rounded-lg border border-slate-700 bg-slate-950 px-3 py-1.5 text-sm text-slate-200 focus:outline-none focus:border-cyan-500"
            >
              {SCANNERS.map((sc) => (
                <option key={sc} value={sc}>
                  {sc === 'ALL' ? 'All Scanners' : sc}
                </option>
              ))}
            </select>
          </div>
        </div>
      </div>

      {error && <AlertBanner type="error" title="Unable to load findings" message={error} />}

      {loading ? (
        <LoadingSpinner label="Loading normalized findings..." />
      ) : !error && visibleFindings.length === 0 ? (
        <EmptyState
          icon={ShieldAlert}
          title="No findings match the current filters"
          description={
            findings.length === 0
              ? 'Run a security scan on a registered project to detect and inspect vulnerabilities.'
              : 'Try clearing or adjusting your severity, scanner, or search filters.'
          }
          action={
            findings.length > 0 && (
              <button
                type="button"
                onClick={() => {
                  setSeverityFilter('ALL');
                  setScannerFilter('ALL');
                  setSearchQuery('');
                }}
                className="rounded-lg border border-slate-700 px-4 py-2 text-sm text-slate-200 hover:bg-slate-800"
              >
                Reset Filters
              </button>
            )
          }
        />
      ) : (
        <div className="rounded-xl border border-slate-800 bg-slate-900/70 overflow-x-auto">
          <table className="w-full text-left text-sm">
            <thead className="bg-slate-950/60 text-xs uppercase text-slate-400 border-b border-slate-800">
              <tr>
                <th className="px-5 py-3 font-medium">Finding ID</th>
                <th className="px-5 py-3 font-medium">Vulnerability Title</th>
                <th className="px-5 py-3 font-medium">Severity</th>
                <th className="px-5 py-3 font-medium">Scanner</th>
                <th className="px-5 py-3 font-medium">File / Dependency</th>
                <th className="px-5 py-3 font-medium">Status</th>
                <th className="px-5 py-3 font-medium">Detected</th>
                <th className="px-5 py-3 font-medium text-right">Action</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-800">
              {visibleFindings.map((finding) => (
                <tr key={finding.id} className="hover:bg-slate-800/40 transition-colors">
                  <td className="px-5 py-3.5 font-mono text-xs text-slate-400">
                    {String(finding.id).slice(0, 8)}
                  </td>
                  <td className="px-5 py-3.5 font-medium text-white max-w-xs truncate">
                    <Link
                      to={`/findings/${finding.id}`}
                      className="hover:text-cyan-300 transition-colors"
                    >
                      {finding.title}
                    </Link>
                  </td>
                  <td className="px-5 py-3.5">
                    <SeverityBadge severity={finding.severity} />
                  </td>
                  <td className="px-5 py-3.5 text-slate-300">{finding.scanner}</td>
                  <td className="px-5 py-3.5 font-mono text-xs text-slate-400 max-w-xs truncate">
                    {finding.file_path || finding.dependency || '—'}
                  </td>
                  <td className="px-5 py-3.5">
                    <StatusBadge status={finding.status || 'OPEN'} />
                  </td>
                  <td className="px-5 py-3.5 text-xs text-slate-400 whitespace-nowrap">
                    {formatDateTime(finding.detected_at)}
                  </td>
                  <td className="px-5 py-3.5 text-right">
                    <Link
                      to={`/findings/${finding.id}`}
                      className="text-xs font-medium text-cyan-400 hover:text-cyan-300"
                    >
                      Details →
                    </Link>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}
    </div>
  );
}
