import { useState } from 'react';
import {
  AlertCircle,
  ArrowLeft,
  CheckCircle2,
  FileSpreadsheet,
  Loader2,
  Upload,
} from 'lucide-react';
import { Link } from 'react-router-dom';
import { Badge } from '../components/ui/Badge';
import { Card } from '../components/ui/Card';
import { apiClient } from '../services/api';

const EXPECTED_HEADERS = [
  'full_name (required)',
  'phone_number (required)',
  'pipeline (required — name or source_type)',
  'email',
  'location',
  'father_name',
  'mother_name',
  'assigned_to (rep email)',
  'status (NEW/CONTACTED/QUALIFIED/CONVERTED/LOST)',
  'notes',
];

export function LeadImportPage() {
  const [file, setFile] = useState(null);
  const [preview, setPreview] = useState(null);
  const [commitResult, setCommitResult] = useState(null);
  const [loading, setLoading] = useState(false);
  const [committing, setCommitting] = useState(false);
  const [error, setError] = useState('');

  function handleFileChange(event) {
    const selected = event.target.files?.[0] || null;
    setFile(selected);
    setPreview(null);
    setCommitResult(null);
    setError('');
  }

  async function handlePreview() {
    if (!file) {
      setError('Select a .csv file to validate.');
      return;
    }
    setLoading(true);
    setError('');
    setCommitResult(null);
    const formData = new FormData();
    formData.append('file', file);
    try {
      const { data } = await apiClient.post('/leads/import/preview/', formData, {
        headers: { 'Content-Type': 'multipart/form-data' },
      });
      setPreview(data);
    } catch (err) {
      setPreview(null);
      setError(
        err.response?.data?.error?.message ||
          err.response?.data?.detail ||
          'Unable to validate the CSV file.'
      );
    } finally {
      setLoading(false);
    }
  }

  async function handleCommit() {
    if (!file) return;
    setCommitting(true);
    setError('');
    const formData = new FormData();
    formData.append('file', file);
    try {
      const { data } = await apiClient.post('/leads/import/', formData, {
        headers: { 'Content-Type': 'multipart/form-data' },
      });
      setCommitResult(data);
      setPreview(null);
    } catch (err) {
      setError(
        err.response?.data?.error?.message ||
          err.response?.data?.detail ||
          'Unable to import leads.'
      );
    } finally {
      setCommitting(false);
    }
  }

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-start justify-between gap-4">
        <div>
          <Link
            to="/leads"
            className="mb-2 inline-flex items-center gap-1.5 text-xs font-medium text-slate-500 hover:text-slate-800"
          >
            <ArrowLeft className="h-3.5 w-3.5" />
            Back to Leads
          </Link>
          <h1 className="text-xl font-semibold tracking-tight text-slate-900">
            Import Leads (CSV)
          </h1>
          <p className="mt-1 text-sm text-slate-600">
            Validate phone numbers, pipelines, and duplicates before importing
            records into PostgreSQL. Existing leads are never overwritten.
          </p>
        </div>
        <Badge tone="info">Admin Only</Badge>
      </div>

      {error && (
        <div
          role="alert"
          className="flex items-start gap-2 rounded-lg border border-rose-200 bg-rose-50 px-4 py-3 text-sm text-rose-700"
        >
          <AlertCircle className="mt-0.5 h-4 w-4 shrink-0" />
          <span>{error}</span>
        </div>
      )}

      {commitResult && (
        <div className="flex items-start gap-3 rounded-lg border border-emerald-200 bg-emerald-50 px-4 py-3 text-sm text-emerald-800">
          <CheckCircle2 className="mt-0.5 h-4 w-4 shrink-0" />
          <div className="space-y-1">
            <p className="font-medium">CSV import complete</p>
            <p className="text-xs text-emerald-700">
              Created: <strong>{commitResult.created}</strong> • Skipped
              duplicates: <strong>{commitResult.skipped_duplicates}</strong> •
              Failed validation: <strong>{commitResult.failed}</strong>
            </p>
          </div>
        </div>
      )}

      <div className="grid gap-6 lg:grid-cols-3">
        <Card className="p-5 lg:col-span-2 space-y-4">
          <div className="flex items-center gap-2">
            <Upload className="h-4 w-4 text-slate-500" />
            <h2 className="text-sm font-semibold text-slate-900">
              Upload CSV File
            </h2>
          </div>

          <input
            type="file"
            accept=".csv,text/csv"
            aria-label="CSV file"
            onChange={handleFileChange}
            className="block w-full rounded-lg border border-dashed border-slate-300 bg-slate-50 p-4 text-sm text-slate-700 file:mr-4 file:rounded-md file:border-0 file:bg-brand-600 file:px-3 file:py-1.5 file:text-xs file:font-medium file:text-white hover:file:bg-brand-700"
          />

          <div className="flex flex-wrap items-center gap-3">
            <button
              type="button"
              disabled={!file || loading || committing}
              onClick={handlePreview}
              className="inline-flex h-9 items-center gap-2 rounded-lg border border-slate-200 bg-white px-4 text-sm font-medium text-slate-700 hover:bg-slate-50 disabled:opacity-50"
            >
              {loading ? (
                <Loader2 className="h-4 w-4 animate-spin" />
              ) : (
                <FileSpreadsheet className="h-4 w-4" />
              )}
              Preview &amp; Validate
            </button>

            {preview && preview.summary.ready_to_import > 0 && (
              <button
                type="button"
                disabled={committing}
                onClick={handleCommit}
                className="inline-flex h-9 items-center gap-2 rounded-lg bg-brand-600 px-4 text-sm font-medium text-white hover:bg-brand-700 disabled:opacity-50"
              >
                {committing && <Loader2 className="h-4 w-4 animate-spin" />}
                Import {preview.summary.ready_to_import} Valid Lead
                {preview.summary.ready_to_import === 1 ? '' : 's'}
              </button>
            )}
          </div>
        </Card>

        <Card className="p-5 space-y-3">
          <h2 className="text-sm font-semibold text-slate-900">
            Supported CSV Columns
          </h2>
          <ul className="space-y-1 text-xs text-slate-600">
            {EXPECTED_HEADERS.map((item) => (
              <li key={item} className="font-mono text-[11px]">
                • {item}
              </li>
            ))}
          </ul>
        </Card>
      </div>

      {preview && (
        <div className="space-y-4">
          <div className="grid gap-4 sm:grid-cols-4">
            <Card className="p-4">
              <p className="text-xs text-slate-500">Total Rows</p>
              <p className="mt-1 text-2xl font-semibold text-slate-900">
                {preview.summary.total_rows}
              </p>
            </Card>
            <Card className="p-4">
              <p className="text-xs text-emerald-600">Ready to Import</p>
              <p className="mt-1 text-2xl font-semibold text-emerald-700">
                {preview.summary.ready_to_import}
              </p>
            </Card>
            <Card className="p-4">
              <p className="text-xs text-amber-600">Skipped Duplicates</p>
              <p className="mt-1 text-2xl font-semibold text-amber-700">
                {preview.summary.skipped_duplicates}
              </p>
            </Card>
            <Card className="p-4">
              <p className="text-xs text-rose-600">Validation Errors</p>
              <p className="mt-1 text-2xl font-semibold text-rose-700">
                {preview.summary.failed_validation}
              </p>
            </Card>
          </div>

          {preview.error_rows.length > 0 && (
            <Card className="overflow-hidden">
              <div className="border-b border-slate-100 px-5 py-3">
                <h3 className="text-sm font-semibold text-rose-700">
                  Validation Errors
                </h3>
              </div>
              <div className="overflow-x-auto">
                <table className="w-full text-left text-xs">
                  <thead className="bg-slate-50 text-[11px] uppercase text-slate-500">
                    <tr>
                      <th className="px-4 py-2">Row</th>
                      <th className="px-4 py-2">Name</th>
                      <th className="px-4 py-2">Phone</th>
                      <th className="px-4 py-2">Errors</th>
                    </tr>
                  </thead>
                  <tbody className="divide-y divide-slate-100">
                    {preview.error_rows.map((row) => (
                      <tr key={row.row}>
                        <td className="px-4 py-2 font-mono">{row.row}</td>
                        <td className="px-4 py-2">{row.full_name || '—'}</td>
                        <td className="px-4 py-2 font-mono">
                          {row.phone_number || '—'}
                        </td>
                        <td className="px-4 py-2 text-rose-600">
                          {row.errors.join(' ')}
                        </td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            </Card>
          )}

          {preview.skipped_rows.length > 0 && (
            <Card className="overflow-hidden">
              <div className="border-b border-slate-100 px-5 py-3">
                <h3 className="text-sm font-semibold text-amber-700">
                  Skipped Duplicates
                </h3>
              </div>
              <div className="overflow-x-auto">
                <table className="w-full text-left text-xs">
                  <thead className="bg-slate-50 text-[11px] uppercase text-slate-500">
                    <tr>
                      <th className="px-4 py-2">Row</th>
                      <th className="px-4 py-2">Name</th>
                      <th className="px-4 py-2">Phone</th>
                      <th className="px-4 py-2">Reason</th>
                    </tr>
                  </thead>
                  <tbody className="divide-y divide-slate-100">
                    {preview.skipped_rows.map((row) => (
                      <tr key={row.row}>
                        <td className="px-4 py-2 font-mono">{row.row}</td>
                        <td className="px-4 py-2">{row.full_name}</td>
                        <td className="px-4 py-2 font-mono">
                          {row.phone_number}
                        </td>
                        <td className="px-4 py-2 text-amber-700">
                          {row.reason}
                        </td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            </Card>
          )}
        </div>
      )}
    </div>
  );
}
