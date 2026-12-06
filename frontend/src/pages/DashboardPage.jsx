import { useCallback, useEffect, useState } from 'react';
import { Link } from 'react-router-dom';
import {
  FolderGit2,
  Radar,
  ShieldAlert,
  AlertOctagon,
  AlertTriangle,
  ShieldCheck,
  RefreshCw,
  ArrowRight,
} from 'lucide-react';
import {
  BarChart,
  Bar,
  XAxis,
  YAxis,
  Tooltip,
  ResponsiveContainer,
  Cell,
} from 'recharts';
import { dashboardApi, extractApiError } from '../api/client';
import { AlertBanner, EmptyState, LoadingSpinner, StatCard } from '../components/Feedback';
import StatusBadge from '../components/StatusBadge';
import { formatDateTime } from '../utils/formatters';

const SEVERITY_COLORS = {
  CRITICAL: '#fb7185',
  HIGH: '#fb923c',
  MEDIUM: '#fbbf24',
  LOW: '#38bdf8',
  INFO: '#94a3b8',
};

export default function DashboardPage() {
  const [summary, setSummary] = useState(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');

  const loadDashboard = useCallback(async () => {
    setLoading(true);
    setError('');
    try {
      const data = await dashboardApi.getSummary();
      setSummary(data);
    } catch (err) {
      setError(extractApiError(err, 'Failed to load dashboard metrics.'));
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    loadDashboard();
  }, [loadDashboard]);

  if (loading) {
    return <LoadingSpinner label="Loading security overview..." />;
  }

  const severityCounts = summary?.severity_counts || {};
  const scannerCounts = summary?.scanner_counts || {};
  const recentScans = summary?.recent_scans || [];
  const totalProjects = summary?.total_projects ?? 0;
  const totalScans = summary?.total_scans ?? 0;
  const totalVulnerabilities = summary?.total_vulnerabilities ?? 0;

  const chartData = [
    { name: 'CRITICAL', count: severityCounts.CRITICAL ?? 0 },
    { name: 'HIGH', count: severityCounts.HIGH ?? 0 },
    { name: 'MEDIUM', count: severityCounts.MEDIUM ?? 0 },
    { name: 'LOW', count: severityCounts.LOW ?? 0 },
    { name: 'INFO', count: severityCounts.INFO ?? 0 },
  ];

  return (
    <div className="space-y-6">
      <div className="flex flex-col sm:flex-row sm:items-center sm:justify-between gap-4">
        <div>
          <h1 className="text-2xl font-bold text-white tracking-tight">Security Dashboard</h1>
          <p className="text-sm text-slate-400 mt-1">
            Real-time vulnerability posture across your registered GitHub repositories.
          </p>
        </div>
        <div className="flex items-center gap-3">
          <button
            type="button"
            onClick={loadDashboard}
            className="inline-flex items-center gap-2 rounded-lg border border-slate-700 bg-slate-900 hover:bg-slate-800 px-3.5 py-2 text-sm text-slate-200 transition-colors"
          >
            <RefreshCw className="w-4 h-4" />
            <span>Refresh</span>
          </button>
          <Link
            to="/projects"
            className="inline-flex items-center gap-2 rounded-lg bg-cyan-500 hover:bg-cyan-400 px-4 py-2 text-sm font-semibold text-slate-950 transition-colors"
          >
            <span>Manage Projects</span>
            <ArrowRight className="w-4 h-4" />
          </Link>
        </div>
      </div>

      {error && (
        <AlertBanner
          type="error"
          title="Unable to load dashboard data"
          message={error}
          action={
            <button
              type="button"
              onClick={loadDashboard}
              className="text-xs font-semibold underline hover:no-underline"
            >
              Retry
            </button>
          }
        />
      )}

      {!error && summary && (
        <>
          {/* Primary Overview Cards */}
          <div className="grid grid-cols-1 sm:grid-cols-2 xl:grid-cols-4 gap-4">
            <StatCard
              label="Total Projects"
              value={totalProjects}
              icon={FolderGit2}
              accent="text-cyan-400"
              sublabel="Registered repositories"
            />
            <StatCard
              label="Total Scans"
              value={totalScans}
              icon={Radar}
              accent="text-indigo-400"
              sublabel="Executed security runs"
            />
            <StatCard
              label="Total Vulnerabilities"
              value={totalVulnerabilities}
              icon={ShieldAlert}
              accent="text-amber-400"
              sublabel="Normalized findings"
            />
            <StatCard
              label="Critical Findings"
              value={severityCounts.CRITICAL ?? 0}
              icon={AlertOctagon}
              accent="text-rose-400"
              sublabel="Immediate action required"
            />
          </div>

          {/* Severity Breakdown Strip */}
          <div className="grid grid-cols-1 sm:grid-cols-3 gap-4">
            <StatCard
              label="High Severity"
              value={severityCounts.HIGH ?? 0}
              icon={AlertTriangle}
              accent="text-orange-400"
            />
            <StatCard
              label="Medium Severity"
              value={severityCounts.MEDIUM ?? 0}
              icon={ShieldAlert}
              accent="text-amber-400"
            />
            <StatCard
              label="Low Severity"
              value={severityCounts.LOW ?? 0}
              icon={ShieldCheck}
              accent="text-sky-400"
            />
          </div>

          {totalScans === 0 ? (
            <EmptyState
              icon={Radar}
              title="No security scans have been executed yet"
              description="Register a public GitHub repository on the Projects page and trigger your first scan with Semgrep, Trivy, and Gitleaks to populate live findings."
              action={
                <Link
                  to="/projects"
                  className="inline-flex items-center gap-2 rounded-lg bg-cyan-500 hover:bg-cyan-400 px-4 py-2 text-sm font-semibold text-slate-950 transition-colors"
                >
                  <span>Add Your First Project</span>
                  <ArrowRight className="w-4 h-4" />
                </Link>
              }
            />
          ) : (
            <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
              {/* Severity Distribution Chart */}
              <div className="lg:col-span-2 rounded-xl border border-slate-800 bg-slate-900/70 p-5">
                <div className="flex items-center justify-between mb-4">
                  <div>
                    <h2 className="text-base font-semibold text-white">Findings by Severity</h2>
                    <p className="text-xs text-slate-400">
                      Aggregated across all completed security scans
                    </p>
                  </div>
                  <Link to="/findings" className="text-xs text-cyan-400 hover:text-cyan-300 font-medium">
                    View all findings →
                  </Link>
                </div>
                <div className="h-64">
                  <ResponsiveContainer width="100%" height="100%">
                    <BarChart data={chartData} margin={{ top: 10, right: 16, left: -12, bottom: 0 }}>
                      <XAxis dataKey="name" stroke="#94a3b8" fontSize={12} tickLine={false} />
                      <YAxis stroke="#94a3b8" fontSize={12} allowDecimals={false} tickLine={false} />
                      <Tooltip
                        cursor={{ fill: 'rgba(148, 163, 184, 0.08)' }}
                        contentStyle={{
                          backgroundColor: '#0f172a',
                          borderColor: '#334155',
                          borderRadius: '0.5rem',
                          color: '#f8fafc',
                        }}
                      />
                      <Bar dataKey="count" radius={[6, 6, 0, 0]}>
                        {chartData.map((entry) => (
                          <Cell key={entry.name} fill={SEVERITY_COLORS[entry.name]} />
                        ))}
                      </Bar>
                    </BarChart>
                  </ResponsiveContainer>
                </div>
              </div>

              {/* Scanner Summary */}
              <div className="rounded-xl border border-slate-800 bg-slate-900/70 p-5 flex flex-col justify-between">
                <div>
                  <h2 className="text-base font-semibold text-white">Scanner Coverage Summary</h2>
                  <p className="text-xs text-slate-400 mt-0.5">
                    Normalized findings grouped by engine
                  </p>
                  <div className="mt-5 space-y-3">
                    {['Semgrep', 'Trivy', 'Gitleaks', 'Checkov'].map((scanner) => (
                      <div
                        key={scanner}
                        className="flex items-center justify-between rounded-lg border border-slate-800 bg-slate-950/60 px-3.5 py-2.5"
                      >
                        <div>
                          <p className="text-sm font-medium text-slate-200">{scanner}</p>
                          <p className="text-[11px] text-slate-500">
                            {scanner === 'Semgrep'
                              ? 'SAST Code Analysis'
                              : scanner === 'Trivy'
                                ? 'Dependencies & Filesystem'
                                : scanner === 'Gitleaks'
                                  ? 'Secret Detection'
                                  : 'IaC Security (Optional)'}
                          </p>
                        </div>
                        <span className="text-sm font-semibold text-white tabular-nums">
                          {scannerCounts[scanner] ?? 0}
                        </span>
                      </div>
                    ))}
                  </div>
                </div>
              </div>
            </div>
          )}

          {/* Recent Scans Table */}
          {recentScans.length > 0 && (
            <div className="rounded-xl border border-slate-800 bg-slate-900/70 overflow-hidden">
              <div className="px-5 py-4 border-b border-slate-800 flex items-center justify-between">
                <h2 className="text-base font-semibold text-white">Recent Scans</h2>
                <Link to="/scans" className="text-xs text-cyan-400 hover:text-cyan-300 font-medium">
                  View all scans →
                </Link>
              </div>
              <div className="overflow-x-auto">
                <table className="w-full text-left text-sm">
                  <thead className="bg-slate-950/60 text-xs uppercase text-slate-400 border-b border-slate-800">
                    <tr>
                      <th className="px-5 py-3 font-medium">Scan ID</th>
                      <th className="px-5 py-3 font-medium">Project</th>
                      <th className="px-5 py-3 font-medium">Status</th>
                      <th className="px-5 py-3 font-medium">Findings</th>
                      <th className="px-5 py-3 font-medium">Started</th>
                      <th className="px-5 py-3 font-medium text-right">Details</th>
                    </tr>
                  </thead>
                  <tbody className="divide-y divide-slate-800">
                    {recentScans.map((scan) => (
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
                        <td className="px-5 py-3.5 tabular-nums text-slate-300">
                          {scan.findings_count ?? 0}
                        </td>
                        <td className="px-5 py-3.5 text-slate-400 text-xs">
                          {formatDateTime(scan.started_at || scan.created_at)}
                        </td>
                        <td className="px-5 py-3.5 text-right">
                          <Link
                            to={`/scans/${scan.id}`}
                            className="text-cyan-400 hover:text-cyan-300 text-xs font-medium"
                          >
                            Inspect →
                          </Link>
                        </td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            </div>
          )}
        </>
      )}
    </div>
  );
}
