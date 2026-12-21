import { useEffect, useState } from 'react';
import {
  AlertCircle,
  Edit3,
  Kanban,
  Loader2,
  Plus,
  Power,
  X,
} from 'lucide-react';
import { useDispatch, useSelector } from 'react-redux';
import { Badge } from '../components/ui/Badge';
import { Card } from '../components/ui/Card';
import { PIPELINE_SOURCE_OPTIONS } from '../config/crmConstants';
import {
  createPipeline,
  fetchPipelines,
  updatePipeline,
} from '../store/pipelinesSlice';

export function PipelinesPage() {
  const dispatch = useDispatch();
  const user = useSelector((state) => state.auth.user);
  const { items, loading, error } = useSelector((state) => state.pipelines);
  const isAdmin = user?.role === 'ADMIN';

  const [modalOpen, setModalOpen] = useState(false);
  const [editing, setEditing] = useState(null);
  const [name, setName] = useState('');
  const [description, setDescription] = useState('');
  const [sourceType, setSourceType] = useState('WEBSITE');
  const [formError, setFormError] = useState('');
  const [saving, setSaving] = useState(false);

  useEffect(() => {
    dispatch(fetchPipelines());
  }, [dispatch]);

  function openCreate() {
    setEditing(null);
    setName('');
    setDescription('');
    setSourceType('WEBSITE');
    setFormError('');
    setModalOpen(true);
  }

  function openEdit(pipeline) {
    setEditing(pipeline);
    setName(pipeline.name);
    setDescription(pipeline.description || '');
    setSourceType(pipeline.source_type);
    setFormError('');
    setModalOpen(true);
  }

  async function handleSubmit(event) {
    event.preventDefault();
    if (!name.trim()) {
      setFormError('Pipeline name is required.');
      return;
    }
    setSaving(true);
    setFormError('');
    const payload = {
      name: name.trim(),
      description: description.trim(),
      source_type: sourceType,
    };

    const action = editing
      ? updatePipeline({ id: editing.id, payload })
      : createPipeline(payload);

    const result = await dispatch(action);
    setSaving(false);
    if (result.error) {
      setFormError(result.payload || 'Unable to save pipeline.');
      return;
    }
    setModalOpen(false);
    dispatch(fetchPipelines());
  }

  async function toggleActive(pipeline) {
    await dispatch(
      updatePipeline({
        id: pipeline.id,
        payload: { is_active: !pipeline.is_active },
      })
    );
  }

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-start justify-between gap-4">
        <div>
          <h1 className="text-xl font-semibold tracking-tight text-slate-900">
            Pipelines
          </h1>
          <p className="mt-1 text-sm text-slate-600">
            Acquisition channels organizing leads across your CRM workspace.
          </p>
        </div>
        {isAdmin && (
          <button
            type="button"
            onClick={openCreate}
            className="inline-flex h-9 items-center gap-2 rounded-lg bg-brand-600 px-4 text-sm font-medium text-white hover:bg-brand-700"
          >
            <Plus className="h-4 w-4" />
            <span>New pipeline</span>
          </button>
        )}
      </div>

      {loading ? (
        <div className="flex items-center justify-center gap-2 py-16 text-sm text-slate-500">
          <Loader2 className="h-4 w-4 animate-spin" />
          <span>Loading pipelines...</span>
        </div>
      ) : error ? (
        <Card className="p-8 text-center text-sm text-rose-600">
          <AlertCircle className="mx-auto mb-2 h-6 w-6" />
          {error}
        </Card>
      ) : items.length === 0 ? (
        <Card className="p-12 text-center">
          <Kanban className="mx-auto h-8 w-8 text-slate-300" />
          <p className="mt-2 text-sm font-medium text-slate-700">
            No pipelines configured yet
          </p>
        </Card>
      ) : (
        <div className="grid gap-4 sm:grid-cols-2 xl:grid-cols-3">
          {items.map((pipeline) => (
            <Card key={pipeline.id} className="flex flex-col justify-between p-5">
              <div className="space-y-2">
                <div className="flex items-start justify-between gap-3">
                  <h2 className="text-sm font-semibold text-slate-900">
                    {pipeline.name}
                  </h2>
                  <Badge tone={pipeline.is_active ? 'success' : 'neutral'}>
                    {pipeline.is_active ? 'Active' : 'Inactive'}
                  </Badge>
                </div>
                <p className="text-xs text-slate-500">
                  {pipeline.description || 'No description provided.'}
                </p>
              </div>

              <div className="mt-5 flex items-center justify-between border-t border-slate-100 pt-3">
                <div className="text-xs text-slate-600">
                  <span className="font-semibold text-slate-900">
                    {pipeline.lead_count ?? 0}
                  </span>{' '}
                  leads • {pipeline.source_type}
                </div>
                {isAdmin && (
                  <div className="flex items-center gap-1.5">
                    <button
                      type="button"
                      onClick={() => openEdit(pipeline)}
                      className="rounded-md border border-slate-200 p-1.5 text-slate-600 hover:bg-slate-50"
                      aria-label={`Edit ${pipeline.name}`}
                    >
                      <Edit3 className="h-3.5 w-3.5" />
                    </button>
                    <button
                      type="button"
                      onClick={() => toggleActive(pipeline)}
                      className="rounded-md border border-slate-200 p-1.5 text-slate-600 hover:bg-slate-50"
                      aria-label={
                        pipeline.is_active
                          ? `Deactivate ${pipeline.name}`
                          : `Activate ${pipeline.name}`
                      }
                    >
                      <Power className="h-3.5 w-3.5" />
                    </button>
                  </div>
                )}
              </div>
            </Card>
          ))}
        </div>
      )}

      {modalOpen && (
        <div
          className="fixed inset-0 z-50 flex items-center justify-center bg-slate-950/50 p-4"
          role="dialog"
          aria-modal="true"
        >
          <div className="w-full max-w-md rounded-xl border border-surface-border bg-white shadow-elevated">
            <div className="flex items-center justify-between border-b border-slate-100 px-5 py-4">
              <h2 className="text-base font-semibold text-slate-900">
                {editing ? 'Edit Pipeline' : 'Create Pipeline'}
              </h2>
              <button
                type="button"
                onClick={() => setModalOpen(false)}
                className="rounded-lg p-1 text-slate-400 hover:bg-slate-100"
              >
                <X className="h-4 w-4" />
              </button>
            </div>
            <form onSubmit={handleSubmit} className="space-y-4 p-5">
              {formError && (
                <p className="rounded-lg border border-rose-200 bg-rose-50 px-3 py-2 text-xs text-rose-700">
                  {formError}
                </p>
              )}
              <div>
                <label className="mb-1 block text-xs font-medium text-slate-700">
                  Name *
                </label>
                <input
                  type="text"
                  value={name}
                  onChange={(e) => setName(e.target.value)}
                  className="h-9 w-full rounded-lg border border-slate-200 px-3 text-sm focus:border-brand-500 focus:outline-none"
                />
              </div>
              <div>
                <label className="mb-1 block text-xs font-medium text-slate-700">
                  Source type
                </label>
                <select
                  value={sourceType}
                  onChange={(e) => setSourceType(e.target.value)}
                  className="h-9 w-full rounded-lg border border-slate-200 bg-white px-3 text-sm focus:border-brand-500 focus:outline-none"
                >
                  {PIPELINE_SOURCE_OPTIONS.map((opt) => (
                    <option key={opt.value} value={opt.value}>
                      {opt.label}
                    </option>
                  ))}
                </select>
              </div>
              <div>
                <label className="mb-1 block text-xs font-medium text-slate-700">
                  Description
                </label>
                <textarea
                  rows={3}
                  value={description}
                  onChange={(e) => setDescription(e.target.value)}
                  className="w-full rounded-lg border border-slate-200 px-3 py-2 text-sm focus:border-brand-500 focus:outline-none"
                />
              </div>
              <div className="flex justify-end gap-2 pt-2">
                <button
                  type="button"
                  onClick={() => setModalOpen(false)}
                  className="h-9 rounded-lg border border-slate-200 px-4 text-sm font-medium text-slate-700 hover:bg-slate-50"
                >
                  Cancel
                </button>
                <button
                  type="submit"
                  disabled={saving}
                  className="inline-flex h-9 items-center gap-2 rounded-lg bg-brand-600 px-4 text-sm font-medium text-white hover:bg-brand-700 disabled:opacity-60"
                >
                  {saving && <Loader2 className="h-4 w-4 animate-spin" />}
                  <span>Save</span>
                </button>
              </div>
            </form>
          </div>
        </div>
      )}
    </div>
  );
}
