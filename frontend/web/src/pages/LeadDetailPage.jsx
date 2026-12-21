import { useEffect, useState } from 'react';
import {
  AlertCircle,
  Archive,
  ArrowLeft,
  Edit3,
  Loader2,
  Mail,
  MapPin,
  Phone,
  UserCheck,
} from 'lucide-react';
import { useDispatch, useSelector } from 'react-redux';
import { Link, useNavigate, useParams } from 'react-router-dom';
import { ActivityTimeline } from '../components/leads/ActivityTimeline';
import { LeadFormModal } from '../components/leads/LeadFormModal';
import { Badge } from '../components/ui/Badge';
import { Card } from '../components/ui/Card';
import { getLeadStatusMeta } from '../config/crmConstants';
import { apiClient } from '../services/api';
import {
  archiveLead,
  assignLead,
  createLeadActivity,
  fetchLeadActivities,
  fetchLeadDetail,
  updateLead,
} from '../store/leadsSlice';
import { fetchPipelines } from '../store/pipelinesSlice';

export function LeadDetailPage() {
  const { id } = useParams();
  const dispatch = useDispatch();
  const navigate = useNavigate();

  const user = useSelector((state) => state.auth.user);
  const {
    selectedLead: lead,
    detailLoading,
    detailError,
    activities,
    activitiesLoading,
  } = useSelector((state) => state.leads);
  const pipelines = useSelector((state) => state.pipelines.items);

  const canManage = user?.role === 'ADMIN' || user?.role === 'MANAGER';

  const [editOpen, setEditOpen] = useState(false);
  const [reps, setReps] = useState([]);
  const [saving, setSaving] = useState(false);
  const [feedback, setFeedback] = useState('');

  useEffect(() => {
    dispatch(fetchLeadDetail(id));
    dispatch(fetchLeadActivities(id));
    dispatch(fetchPipelines());
    if (canManage) {
      apiClient
        .get('/representatives/', { params: { page_size: 100, is_active: true } })
        .then(({ data }) => setReps(data.results || []))
        .catch(() => setReps([]));
    }
  }, [dispatch, id, canManage]);

  async function handleUpdate(payload) {
    setSaving(true);
    const result = await dispatch(updateLead({ id, payload }));
    setSaving(false);
    if (updateLead.fulfilled.match(result)) {
      setEditOpen(false);
      setFeedback('Lead updated.');
      dispatch(fetchLeadActivities(id));
      return null;
    }
    return result.payload || 'Unable to update lead.';
  }

  async function handleAssign(repId) {
    const result = await dispatch(
      assignLead({ id, assigned_to: repId || null })
    );
    if (assignLead.fulfilled.match(result)) {
      setFeedback('Assignment updated.');
      dispatch(fetchLeadActivities(id));
    }
  }

  async function handleArchive() {
    const result = await dispatch(archiveLead(id));
    if (archiveLead.fulfilled.match(result)) {
      navigate('/leads', { replace: true });
    }
  }

  async function handleAddActivity(payload) {
    const result = await dispatch(createLeadActivity({ leadId: id, payload }));
    if (createLeadActivity.fulfilled.match(result)) {
      return null;
    }
    return result.payload || 'Unable to add activity.';
  }

  if (detailLoading) {
    return (
      <div className="flex items-center justify-center gap-2 py-20 text-sm text-slate-500">
        <Loader2 className="h-4 w-4 animate-spin" />
        <span>Loading lead profile...</span>
      </div>
    );
  }

  if (detailError || !lead) {
    return (
      <Card className="p-8 text-center">
        <AlertCircle className="mx-auto h-8 w-8 text-rose-500" />
        <h1 className="mt-2 text-base font-semibold text-slate-900">
          Unable to load lead
        </h1>
        <p className="mt-1 text-sm text-slate-600">
          {detailError || 'You may not have access to this lead.'}
        </p>
        <Link
          to="/leads"
          className="mt-4 inline-flex items-center gap-1.5 text-sm font-medium text-brand-600 hover:underline"
        >
          <ArrowLeft className="h-4 w-4" />
          Back to Leads
        </Link>
      </Card>
    );
  }

  const statusMeta = getLeadStatusMeta(lead.status);

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-start justify-between gap-4">
        <div className="space-y-1">
          <Link
            to="/leads"
            className="inline-flex items-center gap-1 text-xs font-medium text-slate-500 hover:text-slate-800"
          >
            <ArrowLeft className="h-3.5 w-3.5" />
            Back to Leads
          </Link>
          <div className="flex flex-wrap items-center gap-3">
            <h1 className="text-xl font-semibold tracking-tight text-slate-900">
              {lead.full_name}
            </h1>
            <Badge tone={statusMeta.tone}>{statusMeta.label}</Badge>
            {lead.is_archived && <Badge tone="danger">Archived</Badge>}
          </div>
          <p className="font-mono text-xs text-slate-600">
            {lead.normalized_phone_number}
          </p>
        </div>

        <div className="flex items-center gap-2">
          <button
            type="button"
            onClick={() => {
              setFeedback('');
              setEditOpen(true);
            }}
            className="inline-flex h-9 items-center gap-1.5 rounded-lg border border-slate-200 bg-white px-3.5 text-sm font-medium text-slate-700 hover:bg-slate-50"
          >
            <Edit3 className="h-4 w-4" />
            Edit
          </button>
          {canManage && !lead.is_archived && (
            <button
              type="button"
              onClick={handleArchive}
              className="inline-flex h-9 items-center gap-1.5 rounded-lg border border-rose-200 bg-white px-3.5 text-sm font-medium text-rose-600 hover:bg-rose-50"
            >
              <Archive className="h-4 w-4" />
              Archive
            </button>
          )}
        </div>
      </div>

      {feedback && (
        <div className="rounded-lg border border-emerald-200 bg-emerald-50 px-4 py-2.5 text-sm text-emerald-700">
          {feedback}
        </div>
      )}

      <div className="grid gap-6 lg:grid-cols-3">
        <div className="space-y-6 lg:col-span-1">
          <Card className="p-5 space-y-4">
            <h2 className="text-sm font-semibold text-slate-900">
              Contact Details
            </h2>
            <dl className="space-y-3 text-sm">
              <div className="flex items-center gap-2.5 text-slate-700">
                <Phone className="h-4 w-4 text-slate-400" />
                <span className="font-mono text-xs">{lead.phone_number}</span>
              </div>
              <div className="flex items-center gap-2.5 text-slate-700">
                <Mail className="h-4 w-4 text-slate-400" />
                <span>{lead.email || '—'}</span>
              </div>
              <div className="flex items-center gap-2.5 text-slate-700">
                <MapPin className="h-4 w-4 text-slate-400" />
                <span>{lead.location || '—'}</span>
              </div>
            </dl>

            <div className="border-t border-slate-100 pt-4 space-y-2 text-xs">
              <div className="flex justify-between">
                <span className="text-slate-500">Pipeline</span>
                <span className="font-medium text-slate-800">
                  {lead.pipeline?.name || '—'}
                </span>
              </div>
              <div className="flex justify-between">
                <span className="text-slate-500">Father Name</span>
                <span className="text-slate-700">{lead.father_name || '—'}</span>
              </div>
              <div className="flex justify-between">
                <span className="text-slate-500">Mother Name</span>
                <span className="text-slate-700">{lead.mother_name || '—'}</span>
              </div>
              <div className="flex justify-between">
                <span className="text-slate-500">Activities</span>
                <span className="font-medium text-slate-800">
                  {lead.activity_count ?? activities.length}
                </span>
              </div>
              <div className="flex justify-between">
                <span className="text-slate-500">Calls Logged</span>
                <span className="font-medium text-slate-800">
                  {lead.call_count ?? 0}
                </span>
              </div>
            </div>

            {lead.notes && (
              <div className="border-t border-slate-100 pt-4">
                <p className="mb-1 text-xs font-medium text-slate-500">Notes</p>
                <p className="text-sm text-slate-700">{lead.notes}</p>
              </div>
            )}

            <div className="border-t border-slate-100 pt-4 text-[11px] text-slate-400 space-y-1">
              <p>Created: {new Date(lead.created_at).toLocaleString()}</p>
              <p>Updated: {new Date(lead.updated_at).toLocaleString()}</p>
            </div>
          </Card>

          <Card className="p-5 space-y-3">
            <div className="flex items-center gap-2">
              <UserCheck className="h-4 w-4 text-slate-500" />
              <h2 className="text-sm font-semibold text-slate-900">
                Assigned Representative
              </h2>
            </div>

            {canManage ? (
              <select
                aria-label="Assign representative"
                value={lead.assigned_to?.id || ''}
                onChange={(e) => handleAssign(e.target.value)}
                className="h-9 w-full rounded-lg border border-slate-200 bg-white px-3 text-sm focus:border-brand-500 focus:outline-none"
              >
                <option value="">Unassigned</option>
                {reps.map((rep) => (
                  <option key={rep.id} value={rep.id}>
                    {rep.full_name}
                  </option>
                ))}
              </select>
            ) : (
              <p className="text-sm text-slate-700">
                {lead.assigned_to?.full_name || 'Unassigned'}
              </p>
            )}
          </Card>
        </div>

        <div className="lg:col-span-2">
          <ActivityTimeline
            activities={activities}
            loading={activitiesLoading}
            onAddActivity={handleAddActivity}
          />
        </div>
      </div>

      <LeadFormModal
        open={editOpen}
        mode="edit"
        initialLead={lead}
        pipelines={pipelines}
        representatives={reps}
        canAssign={canManage}
        submitting={saving}
        onClose={() => setEditOpen(false)}
        onSubmit={handleUpdate}
      />
    </div>
  );
}
