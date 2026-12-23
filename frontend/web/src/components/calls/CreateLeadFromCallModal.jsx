import { useEffect, useState } from 'react';
import { AlertCircle, Loader2, UserPlus, X } from 'lucide-react';
import { useDispatch } from 'react-redux';
import { apiClient } from '../../services/api';
import { fetchCallHistory, handleCallClaimed } from '../../store/callsSlice';

export function CreateLeadFromCallModal({
  open,
  callId,
  phoneNumber,
  onClose,
  onCreated,
}) {
  const dispatch = useDispatch();

  const [pipelines, setPipelines] = useState([]);
  const [loadingPipelines, setLoadingPipelines] = useState(false);
  const [fullName, setFullName] = useState('');
  const [pipelineId, setPipelineId] = useState('');
  const [location, setLocation] = useState('');
  const [fatherName, setFatherName] = useState('');
  const [motherName, setMotherName] = useState('');
  const [notes, setNotes] = useState('');
  const [submitting, setSubmitting] = useState(false);
  const [error, setError] = useState('');

  useEffect(() => {
    if (!open) return;
    setError('');
    setFullName('');
    setLocation('');
    setFatherName('');
    setMotherName('');
    setNotes('');
    setLoadingPipelines(true);

    apiClient
      .get('/pipelines/', { params: { is_active: true, page_size: 100 } })
      .then(async ({ data }) => {
        let rows = Array.isArray(data) ? data : data.results || [];
        if (rows.length === 0) {
          // For ADMIN/MANAGER testing mock calls when no genuine pipelines exist yet.
          try {
            const sim = await apiClient.get('/calls/simulator/leads/');
            rows = sim.data?.pipelines || [];
          } catch {
            rows = [];
          }
        }
        setPipelines(rows);
        setPipelineId(rows[0]?.id || '');
      })
      .catch(() => {
        setPipelines([]);
        setPipelineId('');
      })
      .finally(() => setLoadingPipelines(false));
  }, [open]);

  if (!open || !callId) return null;

  async function handleSubmit(event) {
    event.preventDefault();
    setError('');

    if (!fullName.trim()) {
      setError('Customer name is required.');
      return;
    }
    if (!pipelineId) {
      setError('Select a pipeline/source.');
      return;
    }

    setSubmitting(true);
    try {
      const { data } = await apiClient.post(`/calls/${callId}/create-lead/`, {
        full_name: fullName.trim(),
        pipeline: pipelineId,
        location: location.trim(),
        father_name: fatherName.trim(),
        mother_name: motherName.trim(),
        notes: notes.trim(),
      });
      if (data.screen_pop) {
        dispatch(
          handleCallClaimed({
            call_log_id: callId,
            keep_active: true,
            screen_pop: data.screen_pop,
          })
        );
      }
      dispatch(fetchCallHistory({ page_size: 15 }));
      if (onCreated) onCreated(data);
      onClose();
    } catch (err) {
      setError(
        err.response?.data?.detail ||
          err.response?.data?.pipeline?.[0] ||
          'Unable to create lead from this call.'
      );
    } finally {
      setSubmitting(false);
    }
  }

  return (
    <div
      role="dialog"
      aria-modal="true"
      aria-labelledby="create-lead-call-title"
      className="fixed inset-0 z-[60] flex items-center justify-center bg-slate-900/45 p-4 backdrop-blur-sm"
    >
      <div className="w-full max-w-lg rounded-xl border border-slate-200 bg-white shadow-elevated">
        <div className="flex items-center justify-between border-b border-slate-100 px-5 py-3.5">
          <div className="flex items-center gap-2">
            <UserPlus className="h-4 w-4 text-brand-600" />
            <h2
              id="create-lead-call-title"
              className="text-sm font-semibold text-slate-900"
            >
              Create Lead from Unknown Caller
            </h2>
          </div>
          <button
            type="button"
            onClick={onClose}
            aria-label="Close modal"
            className="rounded-md p-1 text-slate-400 hover:bg-slate-100 hover:text-slate-700"
          >
            <X className="h-4 w-4" />
          </button>
        </div>

        <form onSubmit={handleSubmit} className="space-y-4 p-5">
          {error && (
            <div
              role="alert"
              className="flex items-start gap-2 rounded-lg border border-rose-200 bg-rose-50 px-3 py-2 text-xs text-rose-700"
            >
              <AlertCircle className="mt-0.5 h-3.5 w-3.5 shrink-0" />
              <span>{error}</span>
            </div>
          )}

          <div>
            <label
              htmlFor="clc-phone"
              className="mb-1 block text-xs font-medium text-slate-600"
            >
              Incoming Phone Number (auto-filled)
            </label>
            <input
              id="clc-phone"
              type="tel"
              value={phoneNumber || ''}
              readOnly
              className="h-9 w-full rounded-lg border border-slate-200 bg-slate-50 px-3 font-mono text-sm text-slate-700"
            />
          </div>

          <div className="grid gap-3 sm:grid-cols-2">
            <div>
              <label
                htmlFor="clc-name"
                className="mb-1 block text-xs font-medium text-slate-600"
              >
                Customer Name *
              </label>
              <input
                id="clc-name"
                type="text"
                value={fullName}
                onChange={(e) => setFullName(e.target.value)}
                placeholder="Full name"
                className="h-9 w-full rounded-lg border border-slate-200 px-3 text-sm focus:border-brand-500 focus:outline-none"
              />
            </div>

            <div>
              <label
                htmlFor="clc-pipeline"
                className="mb-1 block text-xs font-medium text-slate-600"
              >
                Pipeline / Source *
              </label>
              <select
                id="clc-pipeline"
                value={pipelineId}
                disabled={loadingPipelines}
                onChange={(e) => setPipelineId(e.target.value)}
                className="h-9 w-full rounded-lg border border-slate-200 bg-white px-3 text-sm focus:border-brand-500 focus:outline-none"
              >
                {pipelines.length === 0 ? (
                  <option value="">No active pipelines available</option>
                ) : (
                  pipelines.map((p) => (
                    <option key={p.id} value={p.id}>
                      {p.name} ({p.source_type})
                    </option>
                  ))
                )}
              </select>
            </div>
          </div>

          <div className="grid gap-3 sm:grid-cols-3">
            <div>
              <label
                htmlFor="clc-location"
                className="mb-1 block text-xs font-medium text-slate-600"
              >
                Location
              </label>
              <input
                id="clc-location"
                type="text"
                value={location}
                onChange={(e) => setLocation(e.target.value)}
                placeholder="City, Country"
                className="h-9 w-full rounded-lg border border-slate-200 px-3 text-sm focus:border-brand-500 focus:outline-none"
              />
            </div>

            <div>
              <label
                htmlFor="clc-father"
                className="mb-1 block text-xs font-medium text-slate-600"
              >
                Father&apos;s Name
              </label>
              <input
                id="clc-father"
                type="text"
                value={fatherName}
                onChange={(e) => setFatherName(e.target.value)}
                placeholder="Optional"
                className="h-9 w-full rounded-lg border border-slate-200 px-3 text-sm focus:border-brand-500 focus:outline-none"
              />
            </div>

            <div>
              <label
                htmlFor="clc-mother"
                className="mb-1 block text-xs font-medium text-slate-600"
              >
                Mother&apos;s Name
              </label>
              <input
                id="clc-mother"
                type="text"
                value={motherName}
                onChange={(e) => setMotherName(e.target.value)}
                placeholder="Optional"
                className="h-9 w-full rounded-lg border border-slate-200 px-3 text-sm focus:border-brand-500 focus:outline-none"
              />
            </div>
          </div>

          <div>
            <label
              htmlFor="clc-notes"
              className="mb-1 block text-xs font-medium text-slate-600"
            >
              Enquiry Details
            </label>
            <textarea
              id="clc-notes"
              rows={3}
              value={notes}
              onChange={(e) => setNotes(e.target.value)}
              placeholder="Summarize the caller's enquiry or request..."
              className="w-full rounded-lg border border-slate-200 px-3 py-2 text-sm focus:border-brand-500 focus:outline-none"
            />
          </div>

          <div className="flex items-center justify-end gap-2 border-t border-slate-100 pt-3">
            <button
              type="button"
              onClick={onClose}
              className="h-9 rounded-lg border border-slate-200 px-4 text-xs font-medium text-slate-700 hover:bg-slate-50"
            >
              Cancel
            </button>
            <button
              type="submit"
              disabled={submitting || !pipelineId}
              className="inline-flex h-9 items-center gap-1.5 rounded-lg bg-brand-600 px-4 text-xs font-medium text-white hover:bg-brand-700 disabled:opacity-50"
            >
              {submitting && <Loader2 className="h-3.5 w-3.5 animate-spin" />}
              Save Lead
            </button>
          </div>
        </form>
      </div>
    </div>
  );
}
