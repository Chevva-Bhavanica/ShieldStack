import { useCallback, useEffect, useState } from 'react';
import { Link, useNavigate } from 'react-router-dom';
import {
  FolderGit2,
  Plus,
  Play,
  Trash2,
  ExternalLink,
  Search,
  Eye,
} from 'lucide-react';
import { extractApiError, projectsApi } from '../api/client';
import { useToast } from '../context/ToastContext';
import { AlertBanner, EmptyState, LoadingSpinner } from '../components/Feedback';
import StatusBadge from '../components/StatusBadge';
import { formatDateTime, isValidGithubUrl } from '../utils/formatters';

export default function ProjectsPage() {
  const toast = useToast();
  const navigate = useNavigate();

  const [projects, setProjects] = useState([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');
  const [searchQuery, setSearchQuery] = useState('');

  // Create form state
  const [showForm, setShowForm] = useState(false);
  const [name, setName] = useState('');
  const [githubUrl, setGithubUrl] = useState('');
  const [description, setDescription] = useState('');
  const [formError, setFormError] = useState('');
  const [submitting, setSubmitting] = useState(false);

  const [scanningId, setScanningId] = useState(null);
  const [deletingId, setDeletingId] = useState(null);

  const loadProjects = useCallback(async () => {
    setLoading(true);
    setError('');
    try {
      const data = await projectsApi.list();
      setProjects(Array.isArray(data) ? data : []);
    } catch (err) {
      setError(extractApiError(err, 'Failed to load projects.'));
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    loadProjects();
  }, [loadProjects]);

  const handleCreateProject = async (e) => {
    e.preventDefault();
    setFormError('');

    if (!name.trim() || name.trim().length < 2) {
      setFormError('Project name must be at least 2 characters.');
      return;
    }
    if (!isValidGithubUrl(githubUrl)) {
      setFormError(
        'Enter a valid public GitHub HTTPS URL (e.g., https://github.com/owner/repository).',
      );
      return;
    }

    setSubmitting(true);
    try {
      const created = await projectsApi.create({
        name: name.trim(),
        github_url: githubUrl.trim().replace(/\/+$/, ''),
        description: description.trim() || null,
      });
      setProjects((prev) => [created, ...prev]);
      setName('');
      setGithubUrl('');
      setDescription('');
      setShowForm(false);
      toast.success(`Project "${created.name}" registered.`);
    } catch (err) {
      setFormError(extractApiError(err, 'Could not register project.'));
    } finally {
      setSubmitting(false);
    }
  };

  const handleStartScan = async (project) => {
    setScanningId(project.id);
    try {
      const scan = await projectsApi.startScan(project.id);
      toast.success(`Security scan started for "${project.name}".`);
      navigate(`/scans/${scan.id}`);
    } catch (err) {
      toast.error(extractApiError(err, 'Failed to start security scan.'));
    } finally {
      setScanningId(null);
    }
  };

  const handleDeleteProject = async (project) => {
    if (!window.confirm(`Delete project "${project.name}" and its scan history?`)) {
      return;
    }
    setDeletingId(project.id);
    try {
      await projectsApi.remove(project.id);
      setProjects((prev) => prev.filter((item) => item.id !== project.id));
      toast.success(`Deleted "${project.name}".`);
    } catch (err) {
      toast.error(extractApiError(err, 'Failed to delete project.'));
    } finally {
      setDeletingId(null);
    }
  };

  const filteredProjects = projects.filter((p) => {
    const q = searchQuery.trim().toLowerCase();
    if (!q) return true;
    return (
      p.name?.toLowerCase().includes(q) ||
      p.github_url?.toLowerCase().includes(q)
    );
  });

  return (
    <div className="space-y-6">
      <div className="flex flex-col sm:flex-row sm:items-center sm:justify-between gap-4">
        <div>
          <h1 className="text-2xl font-bold text-white tracking-tight">Projects</h1>
          <p className="text-sm text-slate-400 mt-1">
            Register public GitHub repositories and launch isolated security scans.
          </p>
        </div>
        <button
          type="button"
          onClick={() => {
            setShowForm((prev) => !prev);
            setFormError('');
          }}
          className="inline-flex items-center gap-2 rounded-lg bg-cyan-500 hover:bg-cyan-400 px-4 py-2 text-sm font-semibold text-slate-950 transition-colors"
        >
          <Plus className="w-4 h-4" />
          <span>{showForm ? 'Cancel' : 'Add Project'}</span>
        </button>
      </div>

      {showForm && (
        <div className="rounded-xl border border-slate-800 bg-slate-900/80 p-6 space-y-4">
          <h2 className="text-base font-semibold text-white">Register GitHub Repository</h2>
          {formError && <AlertBanner type="error" message={formError} />}
          <form onSubmit={handleCreateProject} noValidate className="grid grid-cols-1 md:grid-cols-2 gap-4">
            <div>
              <label htmlFor="project-name" className="block text-xs font-medium text-slate-300 mb-1.5">
                Project Name
              </label>
              <input
                id="project-name"
                type="text"
                value={name}
                onChange={(e) => setName(e.target.value)}
                placeholder="e.g., Vulnerable Demo Service"
                className="w-full rounded-lg border border-slate-700 bg-slate-950 px-3 py-2 text-sm text-white placeholder-slate-500 focus:outline-none focus:border-cyan-500"
              />
            </div>

            <div>
              <label htmlFor="project-url" className="block text-xs font-medium text-slate-300 mb-1.5">
                GitHub Repository URL
              </label>
              <input
                id="project-url"
                type="url"
                value={githubUrl}
                onChange={(e) => setGithubUrl(e.target.value)}
                placeholder="https://github.com/owner/repository"
                className="w-full rounded-lg border border-slate-700 bg-slate-950 px-3 py-2 text-sm text-white placeholder-slate-500 focus:outline-none focus:border-cyan-500"
              />
            </div>

            <div className="md:col-span-2">
              <label htmlFor="project-desc" className="block text-xs font-medium text-slate-300 mb-1.5">
                Description (Optional)
              </label>
              <input
                id="project-desc"
                type="text"
                value={description}
                onChange={(e) => setDescription(e.target.value)}
                placeholder="Short summary of the repository or service"
                className="w-full rounded-lg border border-slate-700 bg-slate-950 px-3 py-2 text-sm text-white placeholder-slate-500 focus:outline-none focus:border-cyan-500"
              />
            </div>

            <div className="md:col-span-2 flex justify-end gap-3 pt-1">
              <button
                type="button"
                onClick={() => setShowForm(false)}
                className="rounded-lg border border-slate-700 px-4 py-2 text-sm text-slate-300 hover:bg-slate-800"
              >
                Cancel
              </button>
              <button
                type="submit"
                disabled={submitting}
                className="rounded-lg bg-cyan-500 hover:bg-cyan-400 disabled:opacity-60 px-4 py-2 text-sm font-semibold text-slate-950"
              >
                {submitting ? 'Registering...' : 'Save Project'}
              </button>
            </div>
          </form>
        </div>
      )}

      {error && <AlertBanner type="error" title="Error loading projects" message={error} />}

      {!loading && projects.length > 0 && (
        <div className="relative max-w-sm">
          <Search className="w-4 h-4 text-slate-500 absolute left-3 top-1/2 -translate-y-1/2" />
          <input
            type="text"
            value={searchQuery}
            onChange={(e) => setSearchQuery(e.target.value)}
            placeholder="Filter projects by name or URL..."
            className="w-full rounded-lg border border-slate-800 bg-slate-900 pl-9 pr-3 py-2 text-sm text-white placeholder-slate-500 focus:outline-none focus:border-cyan-500"
          />
        </div>
      )}

      {loading ? (
        <LoadingSpinner label="Loading projects..." />
      ) : !error && projects.length === 0 ? (
        <EmptyState
          icon={FolderGit2}
          title="No projects registered yet"
          description="Add a public GitHub repository URL to begin automated Semgrep, Trivy, and Gitleaks scanning."
          action={
            <button
              type="button"
              onClick={() => setShowForm(true)}
              className="inline-flex items-center gap-2 rounded-lg bg-cyan-500 hover:bg-cyan-400 px-4 py-2 text-sm font-semibold text-slate-950"
            >
              <Plus className="w-4 h-4" />
              <span>Add Project</span>
            </button>
          }
        />
      ) : (
        <div className="grid grid-cols-1 lg:grid-cols-2 gap-4">
          {filteredProjects.map((project) => (
            <div
              key={project.id}
              className="rounded-xl border border-slate-800 bg-slate-900/70 p-5 flex flex-col justify-between gap-4"
            >
              <div className="space-y-2">
                <div className="flex items-start justify-between gap-3">
                  <div>
                    <Link
                      to={`/projects/${project.id}`}
                      className="text-base font-semibold text-white hover:text-cyan-300 transition-colors"
                    >
                      {project.name}
                    </Link>
                    <a
                      href={project.github_url}
                      target="_blank"
                      rel="noreferrer"
                      className="flex items-center gap-1.5 text-xs text-cyan-400 hover:underline mt-0.5 break-all"
                    >
                      <span>{project.github_url}</span>
                      <ExternalLink className="w-3 h-3 shrink-0" />
                    </a>
                  </div>
                  {project.latest_scan?.status && (
                    <StatusBadge status={project.latest_scan.status} />
                  )}
                </div>

                {project.description && (
                  <p className="text-xs text-slate-400 leading-relaxed">{project.description}</p>
                )}

                <div className="flex flex-wrap items-center gap-4 pt-1 text-xs text-slate-400">
                  <span>Added: {formatDateTime(project.created_at)}</span>
                  {typeof project.findings_count === 'number' && (
                    <span>Findings: {project.findings_count}</span>
                  )}
                </div>
              </div>

              <div className="flex flex-wrap items-center justify-between gap-2 pt-3 border-t border-slate-800">
                <div className="flex items-center gap-2">
                  <Link
                    to={`/projects/${project.id}`}
                    className="inline-flex items-center gap-1.5 rounded-lg border border-slate-700 bg-slate-950/60 hover:bg-slate-800 px-3 py-1.5 text-xs font-medium text-slate-200 transition-colors"
                  >
                    <Eye className="w-3.5 h-3.5" />
                    <span>Details</span>
                  </Link>
                  <button
                    type="button"
                    onClick={() => handleDeleteProject(project)}
                    disabled={deletingId === project.id}
                    className="inline-flex items-center gap-1.5 rounded-lg border border-rose-500/25 bg-rose-500/10 hover:bg-rose-500/20 disabled:opacity-50 px-3 py-1.5 text-xs font-medium text-rose-300 transition-colors"
                  >
                    <Trash2 className="w-3.5 h-3.5" />
                    <span>{deletingId === project.id ? 'Deleting...' : 'Delete'}</span>
                  </button>
                </div>

                <button
                  type="button"
                  onClick={() => handleStartScan(project)}
                  disabled={scanningId === project.id}
                  className="inline-flex items-center gap-1.5 rounded-lg bg-cyan-500 hover:bg-cyan-400 disabled:opacity-60 px-3.5 py-1.5 text-xs font-semibold text-slate-950 transition-colors"
                >
                  <Play className="w-3.5 h-3.5" />
                  <span>{scanningId === project.id ? 'Starting...' : 'Start Security Scan'}</span>
                </button>
              </div>
            </div>
          ))}
        </div>
      )}
    </div>
  );
}
