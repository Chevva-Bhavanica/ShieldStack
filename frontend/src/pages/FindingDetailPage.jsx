import { useEffect, useState } from 'react';
import { Link, useParams } from 'react-router-dom';
import { ArrowLeft, FileCode2, ShieldCheck, Terminal } from 'lucide-react';
import { extractApiError, findingsApi } from '../api/client';
import { AlertBanner, LoadingSpinner } from '../components/Feedback';
import SeverityBadge from '../components/SeverityBadge';
import StatusBadge from '../components/StatusBadge';
import { formatDateTime } from '../utils/formatters';

export default function FindingDetailPage() {
  const { findingId } = useParams();

  const [finding, setFinding] = useState(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');

  useEffect(() => {
    let active = true;
    async function load() {
      setLoading(true);
      setError('');
      try {
        const data = await findingsApi.get(findingId);
        if (active) setFinding(data);
      } catch (err) {
        if (active) setError(extractApiError(err, 'Failed to load finding details.'));
      } finally {
        if (active) setLoading(false);
      }
    }
    load();
    return () => {
      active = false;
    };
  }, [findingId]);

  if (loading) return <LoadingSpinner label="Loading finding details..." />;

  const evidenceString =
    finding?.raw_evidence !== undefined && finding?.raw_evidence !== null
      ? typeof finding.raw_evidence === 'string'
        ? finding.raw_evidence
        : JSON.stringify(finding.raw_evidence, null, 2)
      : null;

  return (
    <div className="space-y-6">
      <div className="flex items-center justify-between gap-4">
        <Link
          to="/findings"
          className="inline-flex items-center gap-2 text-sm text-slate-400 hover:text-white transition-colors"
        >
          <ArrowLeft className="w-4 h-4" />
          <span>Back to Findings</span>
        </Link>
        {finding?.scan_id && (
          <Link
            to={`/scans/${finding.scan_id}`}
            className="text-xs font-medium text-cyan-400 hover:text-cyan-300"
          >
            View Parent Scan →
          </Link>
        )}
      </div>

      {error && <AlertBanner type="error" title="Unable to load finding" message={error} />}

      {finding && (
        <div className="space-y-6">
          {/* Header Card */}
          <div className="rounded-xl border border-slate-800 bg-slate-900/70 p-6 space-y-4">
            <div className="flex flex-wrap items-center gap-2.5">
              <SeverityBadge severity={finding.severity} />
              <StatusBadge status={finding.status || 'OPEN'} />
              <span className="px-2.5 py-0.5 rounded-full text-xs font-medium bg-slate-800 text-slate-200 border border-slate-700">
                {finding.scanner}
              </span>
              {finding.cve_id && (
                <span className="px-2.5 py-0.5 rounded-full text-xs font-mono bg-indigo-500/15 text-indigo-300 border border-indigo-500/30">
                  {finding.cve_id}
                </span>
              )}
            </div>

            <div>
              <h1 className="text-2xl font-bold text-white">{finding.title}</h1>
              <p className="text-xs text-slate-400 mt-1">
                Finding ID: <span className="font-mono">{finding.id}</span> · Detected{' '}
                {formatDateTime(finding.detected_at)}
              </p>
            </div>

            <div className="pt-3 border-t border-slate-800">
              <h2 className="text-xs font-semibold uppercase tracking-wider text-slate-400 mb-1.5">
                Description
              </h2>
              <p className="text-sm text-slate-200 leading-relaxed whitespace-pre-line">
                {finding.description || 'No description provided by the scanner.'}
              </p>
            </div>
          </div>

          {/* Location & Dependency Metadata */}
          <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
            <div className="rounded-xl border border-slate-800 bg-slate-900/70 p-5">
              <div className="flex items-center gap-2 text-xs font-semibold uppercase tracking-wider text-slate-400">
                <FileCode2 className="w-4 h-4 text-cyan-400" />
                <span>Affected File</span>
              </div>
              <p className="mt-2 font-mono text-sm text-white break-all">
                {finding.file_path || '—'}
              </p>
            </div>

            <div className="rounded-xl border border-slate-800 bg-slate-900/70 p-5">
              <p className="text-xs font-semibold uppercase tracking-wider text-slate-400">
                Line Number
              </p>
              <p className="mt-2 font-mono text-sm text-white">
                {finding.line_number !== null && finding.line_number !== undefined
                  ? `Line ${finding.line_number}`
                  : 'Not applicable'}
              </p>
            </div>

            <div className="rounded-xl border border-slate-800 bg-slate-900/70 p-5">
              <p className="text-xs font-semibold uppercase tracking-wider text-slate-400">
                Affected Dependency
              </p>
              <p className="mt-2 font-mono text-sm text-white break-all">
                {finding.dependency || 'Not applicable'}
              </p>
            </div>
          </div>

          {/* Recommended Remediation */}
          <div className="rounded-xl border border-emerald-500/25 bg-emerald-950/15 p-6 space-y-2">
            <div className="flex items-center gap-2 text-sm font-semibold text-emerald-300">
              <ShieldCheck className="w-4 h-4" />
              <span>Recommended Remediation</span>
            </div>
            <p className="text-sm text-slate-200 leading-relaxed whitespace-pre-line">
              {finding.remediation ||
                'No specific remediation guidance was returned by the scanner for this rule.'}
            </p>
          </div>

          {/* Scanner Raw Evidence */}
          <div className="rounded-xl border border-slate-800 bg-slate-900/70 p-6 space-y-3">
            <div className="flex items-center gap-2 text-sm font-semibold text-white">
              <Terminal className="w-4 h-4 text-cyan-400" />
              <span>Scanner Evidence</span>
            </div>
            {evidenceString ? (
              <pre className="rounded-lg bg-slate-950 border border-slate-800 p-4 text-xs font-mono text-slate-300 overflow-x-auto max-h-96">
                {evidenceString}
              </pre>
            ) : (
              <p className="text-sm text-slate-400">No raw evidence payload stored.</p>
            )}
          </div>
        </div>
      )}
    </div>
  );
}
