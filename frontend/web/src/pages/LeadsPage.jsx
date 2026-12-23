import { useCallback, useEffect, useState } from 'react';
import {
  AlertCircle,
  ChevronLeft,
  ChevronRight,
  Loader2,
  Plus,
  Search,
  Upload,
  Users,
} from 'lucide-react';
import { useDispatch, useSelector } from 'react-redux';
import { Link } from 'react-router-dom';
import { LeadFormModal } from '../components/leads/LeadFormModal';
import { Badge } from '../components/ui/Badge';
import { Card } from '../components/ui/Card';
import { LEAD_STATUS_OPTIONS, getLeadStatusMeta } from '../config/crmConstants';
import { apiClient } from '../services/api';
import { createLead, fetchLeads } from '../store/leadsSlice';
import { fetchPipelines } from '../store/pipelinesSlice';

export function LeadsPage() {
  const dispatch = useDispatch();
  const user = useSelector((state) => state.auth.user);
  const { items, count, page, pageSize, loading, error, saving } = useSelector(
    (state) => state.leads
  );
  const pipelines = useSelector((state) => state.pipelines.items);

  const canAssign = user?.role === 'ADMIN' || user?.role === 'MANAGER';

  const [search, setSearch] = useState('');
  const [statusFilter, setStatusFilter] = useState('');
  const [pipelineFilter, setPipelineFilter] = useState('');
  const [currentPage, setCurrentPage] = useState(1);
  const [modalOpen, setModalOpen] = useState(false);
  const [reps, setReps] = useState([]);
  const [feedback, setFeedback] = useState('');

  const loadLeads = useCallback(() => {
    const params = { page: currentPage };
    if (search.trim()) params.search = search.trim();
    if (statusFilter) params.status = statusFilter;
    if (pipelineFilter) params.pipeline = pipelineFilter;
    dispatch(fetchLeads(params));
  }, [dispatch, currentPage, search, statusFilter, pipelineFilter]);

  useEffect(() => {
    loadLeads();
  }, [loadLeads]);

  useEffect(() => {
    dispatch(fetchPipelines());
    if (canAssign) {
      apiClient
        .get('/representatives/', { params: { page_size: 100, is_active: true } })
        .then(({ data }) => setReps(data.results || []))
        .catch(() => setReps([]));
    }
  }, [dispatch, canAssign]);

  async function handleCreateLead(payload) {
    const result = await dispatch(createLead(payload));
    if (createLead.fulfilled.match(result)) {
      setModalOpen(false);
      setFeedback('Lead created successfully.');
      loadLeads();
      return null;
    }
    return result.payload || 'Unable to create lead.';
  }

  const totalPages = Math.max(1, Math.ceil(count / (pageSize || 20)));

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-start justify-between gap-4">
        <div>
          <h1 className="text-xl font-semibold tracking-tight text-slate-900">
            Leads
          </h1>
          <p className="mt-1 text-sm text-slate-600">
            {count} {count === 1 ? 'lead' : 'leads'} in your authorized workspace.
          </p>
        </div>
        <div className="flex flex-wrap items-center gap-2">
          {user?.role === 'ADMIN' && (
            <Link
              to="/leads/import"
              className="inline-flex h-9 items-center gap-2 rounded-lg border border-slate-200 bg-white px-3.5 text-sm font-medium text-slate-700 hover:bg-slate-50"
            >
              <Upload className="h-4 w-4" />
              <span>Import CSV</span>
            </Link>
          )}
          <button
            type="button"
            onClick={() => {
              setFeedback('');
              setModalOpen(true);
            }}
            className="inline-flex h-9 items-center gap-2 rounded-lg bg-brand-600 px-4 text-sm font-medium text-white hover:bg-brand-700"
          >
            <Plus className="h-4 w-4" />
            <span>New lead</span>
          </button>
        </div>
      </div>

      {feedback && (
        <div className="rounded-lg border border-emerald-200 bg-emerald-50 px-4 py-2.5 text-sm text-emerald-700">
          {feedback}
        </div>
      )}

      <Card className="p-4">
        <div className="flex flex-wrap items-center gap-3">
          <div className="relative min-w-[220px] flex-1">
            <Search className="pointer-events-none absolute left-3 top-1/2 h-4 w-4 -translate-y-1/2 text-slate-400" />
            <input
              type="search"
              placeholder="Search name, phone, email, location..."
              aria-label="Search leads"
              value={search}
              onChange={(e) => {
                setSearch(e.target.value);
                setCurrentPage(1);
              }}
              className="h-9 w-full rounded-lg border border-slate-200 bg-slate-50 pl-9 pr-3 text-sm focus:border-brand-500 focus:bg-white focus:outline-none"
            />
          </div>

          <select
            aria-label="Filter by status"
            value={statusFilter}
            onChange={(e) => {
              setStatusFilter(e.target.value);
              setCurrentPage(1);
            }}
            className="h-9 rounded-lg border border-slate-200 bg-white px-3 text-sm text-slate-700 focus:border-brand-500 focus:outline-none"
          >
            <option value="">All statuses</option>
            {LEAD_STATUS_OPTIONS.map((opt) => (
              <option key={opt.value} value={opt.value}>
                {opt.label}
              </option>
            ))}
          </select>

          <select
            aria-label="Filter by pipeline"
            value={pipelineFilter}
            onChange={(e) => {
              setPipelineFilter(e.target.value);
              setCurrentPage(1);
            }}
            className="h-9 rounded-lg border border-slate-200 bg-white px-3 text-sm text-slate-700 focus:border-brand-500 focus:outline-none"
          >
            <option value="">All pipelines</option>
            {pipelines.map((p) => (
              <option key={p.id} value={p.id}>
                {p.name}
              </option>
            ))}
          </select>
        </div>
      </Card>

      <Card className="overflow-hidden">
        {loading ? (
          <div className="flex items-center justify-center gap-2 py-16 text-sm text-slate-500">
            <Loader2 className="h-4 w-4 animate-spin" />
            <span>Loading leads...</span>
          </div>
        ) : error ? (
          <div className="flex items-center justify-center gap-2 py-16 text-sm text-rose-600">
            <AlertCircle className="h-4 w-4" />
            <span>{error}</span>
          </div>
        ) : items.length === 0 ? (
          <div className="flex flex-col items-center justify-center py-16 text-center">
            <Users className="h-8 w-8 text-slate-300" />
            <p className="mt-2 text-sm font-medium text-slate-700">
              No leads found
            </p>
            <p className="mt-1 text-xs text-slate-500">
              Adjust your search filters or create a new lead to get started.
            </p>
          </div>
        ) : (
          <>
            <div className="overflow-x-auto">
              <table className="w-full min-w-[700px] text-left text-sm">
                <thead>
                  <tr className="border-b border-slate-100 bg-slate-50/70 text-[11px] font-semibold uppercase tracking-wider text-slate-500">
                    <th className="px-5 py-3">Lead</th>
                    <th className="px-4 py-3">Phone</th>
                    <th className="px-4 py-3">Pipeline</th>
                    <th className="px-4 py-3">Status</th>
                    <th className="px-4 py-3">Representative</th>
                    <th className="px-5 py-3 text-right">Created</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-slate-100">
                  {items.map((lead) => {
                    const statusMeta = getLeadStatusMeta(lead.status);
                    return (
                      <tr
                        key={lead.id}
                        className="transition-colors hover:bg-slate-50/80"
                      >
                        <td className="px-5 py-3">
                          <Link
                            to={`/leads/${lead.id}`}
                            className="font-medium text-slate-900 hover:text-brand-600"
                          >
                            {lead.full_name}
                          </Link>
                          <p className="text-xs text-slate-500">
                            {lead.email || lead.location || '—'}
                          </p>
                        </td>
                        <td className="px-4 py-3 font-mono text-xs text-slate-700">
                          {lead.normalized_phone_number}
                        </td>
                        <td className="px-4 py-3 text-xs text-slate-700">
                          {lead.pipeline_name}
                        </td>
                        <td className="px-4 py-3">
                          <Badge tone={statusMeta.tone}>
                            {statusMeta.label}
                          </Badge>
                        </td>
                        <td className="px-4 py-3 text-xs text-slate-600">
                          {lead.assigned_to?.full_name || 'Unassigned'}
                        </td>
                        <td className="px-5 py-3 text-right text-xs text-slate-500">
                          {new Date(lead.created_at).toLocaleDateString()}
                        </td>
                      </tr>
                    );
                  })}
                </tbody>
              </table>
            </div>

            <div className="flex items-center justify-between border-t border-slate-100 px-5 py-3 text-xs text-slate-600">
              <span>
                Page {page} of {totalPages} ({count} total)
              </span>
              <div className="flex items-center gap-2">
                <button
                  type="button"
                  disabled={page <= 1}
                  onClick={() => setCurrentPage((p) => Math.max(1, p - 1))}
                  className="inline-flex h-8 items-center gap-1 rounded-lg border border-slate-200 px-2.5 hover:bg-slate-50 disabled:opacity-40"
                >
                  <ChevronLeft className="h-3.5 w-3.5" />
                  Prev
                </button>
                <button
                  type="button"
                  disabled={page >= totalPages}
                  onClick={() =>
                    setCurrentPage((p) => Math.min(totalPages, p + 1))
                  }
                  className="inline-flex h-8 items-center gap-1 rounded-lg border border-slate-200 px-2.5 hover:bg-slate-50 disabled:opacity-40"
                >
                  Next
                  <ChevronRight className="h-3.5 w-3.5" />
                </button>
              </div>
            </div>
          </>
        )}
      </Card>

      <LeadFormModal
        open={modalOpen}
        mode="create"
        pipelines={pipelines}
        representatives={reps}
        canAssign={canAssign}
        submitting={saving}
        onClose={() => setModalOpen(false)}
        onSubmit={handleCreateLead}
      />
    </div>
  );
}
