import { useCallback, useEffect, useState } from 'react';
import { Link, useNavigate, useParams } from 'react-router-dom';
import { ArrowLeft, ExternalLink, Play, Radar, ShieldAlert } from 'lucide-react';
import { extractApiError, projectsApi } from '../api/client';
import { useToast } from '../context/ToastContext';
import { AlertBanner, EmptyState, LoadingSpinner } from '../components/Feedback';
import SeverityBadge from '../components/SeverityBadge';
import StatusBadge from '../components/StatusBadge';
import { formatDateTime } from '../utils/formatters';

export default function ProjectDetailPage() {
  const { projectId } = useParams();
  const navigate = useNavigate();
  const toast = useToast();

  const [project, setProject] = useState(null);
  const [scans, setScans] = useState([]);
  const [findings, setFindings] = useState([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');
  const [startingScan, setStartingScan] = useState(false);

  const loadProjectData = useCallback(async () => {
    setLoading(true);
    setError('');
    try {
      const [projData, scanData, findingData] = await Promise.all([
        projectsApi.get(projectId),
        projectsApi.listScans(projectId),
        projectsApi.listFindings(projectId),
      ]);
      setProject(projData);
      setScans(Array.isArray(scanData) ? scanData : []);
      setFindings(Array.isArray(findingData) ? findingData : []);
    } catch (err) {
      setError(extractApiError(err, 'Failed to load project details.'));
    } finally {
      setLoading(false);
    }
  }, [projectId]);

  useEffect(() => {
    loadProjectData();
  }, [loadProjectData]);

  const handleStartScan = async () => {
    setStartingScan(true);
    try {
      const scan = await projectsApi.startScan(projectId);
      toast.success('Security scan started.');
      navigate(`/scans/${scan.id}`);
    } catch (err) {
      toast.error(extractApiError(err, 'Failed to start security scan.'));
    } finally {
      setStartingScan(false);
    }
  };

  if (loading) return <LoadingSpinner label="Loading project details..." />;

  return (
    <div className="space-y-6">
      <div className="flex items-center justify-between gap-4">
        <Link
          to="/projects"
          className="inline-flex items-center gap-2 text-sm text-slate-400 hover:text-white transition-colors"
        >
          <ArrowLeft className="w-4 h-4" />
          <span>Back to Projects</span>
        </Link>
        {project && (
          <button
            type="button"
            onClick={handleStartScan}
            disabled={startingScan}
            className="inline-flex items-center gap-2 rounded-lg bg-cyan-500 hover:bg-cyan-400 disabled:opacity-60 px-4 py-2 text-sm font-semibold text-slate-950"
          >
            <Play className="w-4 h-4" />
            <span>{startingScan ? 'Starting Scan...' : 'Start Security Scan'}</span>
          </button>
        )}
      </div>

      {error && <AlertBanner type="error" message={error} />}

      {project && (
        <>
          <div className="rounded-xl border border-slate-800 bg-slate-900/70 p-6 space-y-2">
            <h1 className="text-2xl font-bold text-white">{project.name}</h1>
            <a
              href={project.github_url}
              target="_blank"
              rel="noreferrer"
              className="inline-flex items-center gap-1.5 text-sm text-cyan-400 hover:underline"
            >
              <span>{project.github_url}</span>
              <ExternalLink className="w-3.5 h-3.5" />
            </a>
            {project.description && (
              <p className="text-sm text-slate-300 pt-1">{project.description}</p>
            )}
            <p className="text-xs text-slate-500 pt-1">
              Registered: {formatDateTime(project.created_at)}
            </p>
          </div>

          <div className="space-y-3">
            <h2 className="text-lg font-semibold text-white">Scan History ({scans.length})</h2>
            {scans.length === 0 ? (
              <EmptyState
                icon={Radar}
                title="No scans for this project yet"
                description="Click 'Start Security Scan' above to run Semgrep, Trivy, and Gitleaks."
              />
            ) : (
              <div className="rounded-xl border border-slate-800 bg-slate-900/70 overflow-x-auto">
                <table className="w-full text-left text-sm">
                  <thead className="bg-slate-950/60 text-xs uppercase text-slate-400 border-b border-slate-800">
                    <tr>
                      <th className="px-5 py-3 font-medium">Scan ID</th>
                      <th className="px-5 py-3 font-medium">Status</th>
                      <th className="px-5 py-3 font-medium">Started</th>
                      <th className="px-5 py-3 font-medium">Completed</th>
                      <th className="px-5 py-3 font-medium text-right">Action</th>
                    </tr>
                  </thead>
                  <tbody className="divide-y divide-slate-800">
                    {scans.map((scan) => (
                      <tr key={scan.id} className="hover:bg-slate-800/40">
                        <td className="px-5 py-3 font-mono text-xs text-slate-300">
                          {String(scan.id).slice(0, 8)}
                        </td>
                        <td className="px-5 py-3">
                          <StatusBadge status={scan.status} />
                        </td>
                        <td className="px-5 py-3 text-xs text-slate-400">
                          {formatDateTime(scan.started_at || scan.created_at)}
                        </td>
                        <td className="px-5 py-3 text-xs text-slate-400">
                          {formatDateTime(scan.completed_at)}
                        </td>
                        <td className="px-5 py-3 text-right">
                          <Link
                            to={`/scans/${scan.id}`}
                            className="text-xs font-medium text-cyan-400 hover:text-cyan-300"
                          >
                            View Scan →
                          </Link>
                        </td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            )}
          </div>

          <div className="space-y-3">
            <h2 className="text-lg font-semibold text-white">Findings ({findings.length})</h2>
            {findings.length === 0 ? (
              <EmptyState
                icon={ShieldAlert}
                title="No findings recorded"
                description="Findings detected by security scanners will appear here."
              />
            ) : (
              <div className="rounded-xl border border-slate-800 bg-slate-900/70 overflow-x-auto">
                <table className="w-full text-left text-sm">
                  <thead className="bg-slate-950/60 text-xs uppercase text-slate-400 border-b border-slate-800">
                    <tr>
                      <th className="px-5 py-3 font-medium">Title</th>
                      <th className="px-5 py-3 font-medium">Severity</th>
                      <th className="px-5 py-3 font-medium">Scanner</th>
                      <th className="px-5 py-3 font-medium">Location</th>
                      <th className="px-5 py-3 font-medium text-right">Details</th>
                    </tr>
                  </thead>
                  <tbody className="divide-y divide-slate-800">
                    {findings.map((finding) => (
                      <tr key={finding.id} className="hover:bg-slate-800/40">
                        <td className="px-5 py-3 font-medium text-white">{finding.title}</td>
                        <td className="px-5 py-3">
                          <SeverityBadge severity={finding.severity} />
                        </td>
                        <td className="px-5 py-3 text-slate-300">{finding.scanner}</td>
                        <td className="px-5 py-3 font-mono text-xs text-slate-400">
                          {finding.file_path || finding.dependency || '—'}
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
