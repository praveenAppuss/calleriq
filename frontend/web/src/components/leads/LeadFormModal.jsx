import { useEffect, useState } from 'react';
import { AlertCircle, Loader2, X } from 'lucide-react';
import { LEAD_STATUS_OPTIONS } from '../../config/crmConstants';

const EMPTY_FORM = {
  full_name: '',
  phone_number: '',
  email: '',
  location: '',
  father_name: '',
  mother_name: '',
  pipeline: '',
  assigned_to: '',
  status: 'NEW',
  notes: '',
};

export function LeadFormModal({
  open,
  mode = 'create',
  initialLead = null,
  pipelines = [],
  representatives = [],
  canAssign = false,
  submitting = false,
  onClose,
  onSubmit,
}) {
  const [form, setForm] = useState(EMPTY_FORM);
  const [error, setError] = useState('');

  useEffect(() => {
    if (!open) return;
    setError('');
    if (mode === 'edit' && initialLead) {
      setForm({
        full_name: initialLead.full_name || '',
        phone_number: initialLead.phone_number || '',
        email: initialLead.email || '',
        location: initialLead.location || '',
        father_name: initialLead.father_name || '',
        mother_name: initialLead.mother_name || '',
        pipeline: initialLead.pipeline?.id || initialLead.pipeline || '',
        assigned_to: initialLead.assigned_to?.id || '',
        status: initialLead.status || 'NEW',
        notes: initialLead.notes || '',
      });
    } else {
      setForm({
        ...EMPTY_FORM,
        pipeline: pipelines.find((p) => p.is_active)?.id || '',
      });
    }
  }, [open, mode, initialLead, pipelines]);

  if (!open) return null;

  function handleChange(field, value) {
    setForm((prev) => ({ ...prev, [field]: value }));
  }

  async function handleSubmit(event) {
    event.preventDefault();
    setError('');

    if (!form.full_name.trim()) {
      setError('Full name is required.');
      return;
    }
    if (!form.phone_number.trim()) {
      setError('Phone number with country code is required (e.g. +14155550199).');
      return;
    }
    if (!form.pipeline) {
      setError('Please select a pipeline.');
      return;
    }

    const payload = {
      full_name: form.full_name.trim(),
      phone_number: form.phone_number.trim(),
      email: form.email.trim(),
      location: form.location.trim(),
      father_name: form.father_name.trim(),
      mother_name: form.mother_name.trim(),
      pipeline: form.pipeline,
      status: form.status,
      notes: form.notes.trim(),
    };

    if (canAssign) {
      payload.assigned_to = form.assigned_to || null;
    }

    const resultError = await onSubmit(payload);
    if (resultError) {
      setError(resultError);
    }
  }

  return (
    <div
      className="fixed inset-0 z-50 flex items-center justify-center bg-slate-950/50 p-4"
      role="dialog"
      aria-modal="true"
      aria-labelledby="lead-modal-title"
    >
      <div className="max-h-[90vh] w-full max-w-2xl overflow-y-auto rounded-xl border border-surface-border bg-white shadow-elevated">
        <div className="flex items-center justify-between border-b border-slate-100 px-6 py-4">
          <h2
            id="lead-modal-title"
            className="text-base font-semibold text-slate-900"
          >
            {mode === 'edit' ? 'Edit Lead' : 'Create New Lead'}
          </h2>
          <button
            type="button"
            onClick={onClose}
            className="rounded-lg p-1.5 text-slate-400 hover:bg-slate-100 hover:text-slate-600"
            aria-label="Close modal"
          >
            <X className="h-4 w-4" />
          </button>
        </div>

        <form onSubmit={handleSubmit} className="space-y-4 p-6" noValidate>
          {error && (
            <div
              role="alert"
              className="flex items-start gap-2 rounded-lg border border-rose-200 bg-rose-50 px-3.5 py-2.5 text-sm text-rose-700"
            >
              <AlertCircle className="mt-0.5 h-4 w-4 shrink-0" />
              <span>{error}</span>
            </div>
          )}

          <div className="grid gap-4 sm:grid-cols-2">
            <div>
              <label
                htmlFor="lead-full-name"
                className="mb-1 block text-xs font-medium text-slate-700"
              >
                Full name *
              </label>
              <input
                id="lead-full-name"
                type="text"
                value={form.full_name}
                onChange={(e) => handleChange('full_name', e.target.value)}
                className="h-9 w-full rounded-lg border border-slate-200 px-3 text-sm focus:border-brand-500 focus:outline-none focus:ring-2 focus:ring-brand-500/15"
              />
            </div>

            <div>
              <label
                htmlFor="lead-phone"
                className="mb-1 block text-xs font-medium text-slate-700"
              >
                Phone number (with country code) *
              </label>
              <input
                id="lead-phone"
                type="tel"
                placeholder="+14155550199"
                value={form.phone_number}
                onChange={(e) => handleChange('phone_number', e.target.value)}
                className="h-9 w-full rounded-lg border border-slate-200 px-3 text-sm focus:border-brand-500 focus:outline-none focus:ring-2 focus:ring-brand-500/15"
              />
            </div>

            <div>
              <label
                htmlFor="lead-email"
                className="mb-1 block text-xs font-medium text-slate-700"
              >
                Email
              </label>
              <input
                id="lead-email"
                type="email"
                value={form.email}
                onChange={(e) => handleChange('email', e.target.value)}
                className="h-9 w-full rounded-lg border border-slate-200 px-3 text-sm focus:border-brand-500 focus:outline-none focus:ring-2 focus:ring-brand-500/15"
              />
            </div>

            <div>
              <label
                htmlFor="lead-location"
                className="mb-1 block text-xs font-medium text-slate-700"
              >
                Location
              </label>
              <input
                id="lead-location"
                type="text"
                value={form.location}
                onChange={(e) => handleChange('location', e.target.value)}
                className="h-9 w-full rounded-lg border border-slate-200 px-3 text-sm focus:border-brand-500 focus:outline-none focus:ring-2 focus:ring-brand-500/15"
              />
            </div>

            <div>
              <label
                htmlFor="lead-father"
                className="mb-1 block text-xs font-medium text-slate-700"
              >
                Father name
              </label>
              <input
                id="lead-father"
                type="text"
                value={form.father_name}
                onChange={(e) => handleChange('father_name', e.target.value)}
                className="h-9 w-full rounded-lg border border-slate-200 px-3 text-sm focus:border-brand-500 focus:outline-none focus:ring-2 focus:ring-brand-500/15"
              />
            </div>

            <div>
              <label
                htmlFor="lead-mother"
                className="mb-1 block text-xs font-medium text-slate-700"
              >
                Mother name
              </label>
              <input
                id="lead-mother"
                type="text"
                value={form.mother_name}
                onChange={(e) => handleChange('mother_name', e.target.value)}
                className="h-9 w-full rounded-lg border border-slate-200 px-3 text-sm focus:border-brand-500 focus:outline-none focus:ring-2 focus:ring-brand-500/15"
              />
            </div>

            <div>
              <label
                htmlFor="lead-pipeline"
                className="mb-1 block text-xs font-medium text-slate-700"
              >
                Pipeline *
              </label>
              <select
                id="lead-pipeline"
                value={form.pipeline}
                onChange={(e) => handleChange('pipeline', e.target.value)}
                className="h-9 w-full rounded-lg border border-slate-200 bg-white px-3 text-sm focus:border-brand-500 focus:outline-none focus:ring-2 focus:ring-brand-500/15"
              >
                <option value="">Select pipeline</option>
                {pipelines
                  .filter((p) => p.is_active || p.id === form.pipeline)
                  .map((p) => (
                    <option key={p.id} value={p.id}>
                      {p.name}
                    </option>
                  ))}
              </select>
            </div>

            <div>
              <label
                htmlFor="lead-status"
                className="mb-1 block text-xs font-medium text-slate-700"
              >
                Status
              </label>
              <select
                id="lead-status"
                value={form.status}
                onChange={(e) => handleChange('status', e.target.value)}
                className="h-9 w-full rounded-lg border border-slate-200 bg-white px-3 text-sm focus:border-brand-500 focus:outline-none focus:ring-2 focus:ring-brand-500/15"
              >
                {LEAD_STATUS_OPTIONS.map((opt) => (
                  <option key={opt.value} value={opt.value}>
                    {opt.label}
                  </option>
                ))}
              </select>
            </div>

            {canAssign && (
              <div className="sm:col-span-2">
                <label
                  htmlFor="lead-assignee"
                  className="mb-1 block text-xs font-medium text-slate-700"
                >
                  Assigned representative
                </label>
                <select
                  id="lead-assignee"
                  value={form.assigned_to}
                  onChange={(e) => handleChange('assigned_to', e.target.value)}
                  className="h-9 w-full rounded-lg border border-slate-200 bg-white px-3 text-sm focus:border-brand-500 focus:outline-none focus:ring-2 focus:ring-brand-500/15"
                >
                  <option value="">Unassigned</option>
                  {representatives.map((rep) => (
                    <option key={rep.id} value={rep.id}>
                      {rep.full_name} ({rep.email})
                    </option>
                  ))}
                </select>
              </div>
            )}

            <div className="sm:col-span-2">
              <label
                htmlFor="lead-notes"
                className="mb-1 block text-xs font-medium text-slate-700"
              >
                Notes
              </label>
              <textarea
                id="lead-notes"
                rows={3}
                value={form.notes}
                onChange={(e) => handleChange('notes', e.target.value)}
                className="w-full rounded-lg border border-slate-200 px-3 py-2 text-sm focus:border-brand-500 focus:outline-none focus:ring-2 focus:ring-brand-500/15"
              />
            </div>
          </div>

          <div className="flex items-center justify-end gap-2 border-t border-slate-100 pt-4">
            <button
              type="button"
              onClick={onClose}
              className="h-9 rounded-lg border border-slate-200 px-4 text-sm font-medium text-slate-700 hover:bg-slate-50"
            >
              Cancel
            </button>
            <button
              type="submit"
              disabled={submitting}
              className="inline-flex h-9 items-center gap-2 rounded-lg bg-brand-600 px-4 text-sm font-medium text-white hover:bg-brand-700 disabled:opacity-60"
            >
              {submitting && <Loader2 className="h-4 w-4 animate-spin" />}
              <span>{mode === 'edit' ? 'Save changes' : 'Create lead'}</span>
            </button>
          </div>
        </form>
      </div>
    </div>
  );
}
