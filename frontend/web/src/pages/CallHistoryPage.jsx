import { useEffect, useState } from 'react';
import {
  AlertCircle,
  ChevronLeft,
  ChevronRight,
  Loader2,
  PhoneCall,
  PhoneIncoming,
  PhoneOutgoing,
  Search,
} from 'lucide-react';
import { useDispatch, useSelector } from 'react-redux';
import { Link } from 'react-router-dom';
import { Badge } from '../components/ui/Badge';
import { Card } from '../components/ui/Card';
import { fetchCallHistory } from '../store/callsSlice';

const STATUS_TONE = {
  RINGING: 'warning',
  ANSWERED: 'info',
  COMPLETED: 'success',
  REJECTED: 'danger',
  MISSED: 'danger',
  FAILED: 'danger',
  BUSY: 'warning',
  CANCELLED: 'neutral',
};

export function CallHistoryPage() {
  const dispatch = useDispatch();
  const {
    history,
    historyCount,
    historyPage,
    historyPageSize,
    historyLoading,
    historyError,
  } = useSelector((state) => state.calls);

  const [search, setSearch] = useState('');
  const [direction, setDirection] = useState('');
  const [statusFilter, setStatusFilter] = useState('');
  const [page, setPage] = useState(1);

  useEffect(() => {
    const params = { page };
    if (search.trim()) params.search = search.trim();
    if (direction) params.direction = direction;
    if (statusFilter) params.status = statusFilter;
    dispatch(fetchCallHistory(params));
  }, [dispatch, page, search, direction, statusFilter]);

  const totalPages = Math.max(1, Math.ceil(historyCount / (historyPageSize || 20)));

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-xl font-semibold tracking-tight text-slate-900">
          Call History
        </h1>
        <p className="mt-1 text-sm text-slate-600">
          {historyCount} {historyCount === 1 ? 'call record' : 'call records'} in
          your authorized view.
        </p>
      </div>

      <Card className="p-4">
        <div className="flex flex-wrap items-center gap-3">
          <div className="relative min-w-[220px] flex-1">
            <Search className="pointer-events-none absolute left-3 top-1/2 h-4 w-4 -translate-y-1/2 text-slate-400" />
            <input
              type="search"
              value={search}
              onChange={(e) => {
                setSearch(e.target.value);
                setPage(1);
              }}
              placeholder="Search phone number, lead, or call ID..."
              aria-label="Search call history"
              className="h-9 w-full rounded-lg border border-slate-200 bg-slate-50 pl-9 pr-3 text-sm focus:border-brand-500 focus:bg-white focus:outline-none"
            />
          </div>

          <select
            aria-label="Filter by direction"
            value={direction}
            onChange={(e) => {
              setDirection(e.target.value);
              setPage(1);
            }}
            className="h-9 rounded-lg border border-slate-200 bg-white px-3 text-sm text-slate-700 focus:border-brand-500 focus:outline-none"
          >
            <option value="">All directions</option>
            <option value="INBOUND">Inbound</option>
            <option value="OUTBOUND">Outbound</option>
          </select>

          <select
            aria-label="Filter by status"
            value={statusFilter}
            onChange={(e) => {
              setStatusFilter(e.target.value);
              setPage(1);
            }}
            className="h-9 rounded-lg border border-slate-200 bg-white px-3 text-sm text-slate-700 focus:border-brand-500 focus:outline-none"
          >
            <option value="">All statuses</option>
            <option value="RINGING">Ringing</option>
            <option value="ANSWERED">Answered</option>
            <option value="COMPLETED">Completed</option>
            <option value="REJECTED">Rejected</option>
            <option value="MISSED">Missed</option>
            <option value="FAILED">Failed</option>
          </select>
        </div>
      </Card>

      <Card className="overflow-hidden">
        {historyLoading ? (
          <div className="flex items-center justify-center gap-2 py-16 text-sm text-slate-500">
            <Loader2 className="h-4 w-4 animate-spin" />
            <span>Loading call history...</span>
          </div>
        ) : historyError ? (
          <div className="flex items-center justify-center gap-2 py-16 text-sm text-rose-600">
            <AlertCircle className="h-4 w-4" />
            <span>{historyError}</span>
          </div>
        ) : history.length === 0 ? (
          <div className="flex flex-col items-center justify-center py-16 text-center">
            <PhoneCall className="h-8 w-8 text-slate-300" />
            <p className="mt-2 text-sm font-medium text-slate-700">
              No call logs found
            </p>
          </div>
        ) : (
          <>
            <div className="overflow-x-auto">
              <table className="w-full min-w-[700px] text-left text-sm">
                <thead>
                  <tr className="border-b border-slate-100 bg-slate-50/70 text-[11px] font-semibold uppercase tracking-wider text-slate-500">
                    <th className="px-5 py-3">Caller</th>
                    <th className="px-4 py-3">Direction</th>
                    <th className="px-4 py-3">Status</th>
                    <th className="px-4 py-3">Representative</th>
                    <th className="px-4 py-3">Duration</th>
                    <th className="px-5 py-3 text-right">Started</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-slate-100">
                  {history.map((call) => (
                    <tr key={call.id} className="hover:bg-slate-50/80">
                      <td className="px-5 py-3">
                        {call.lead ? (
                          <Link
                            to={`/leads/${call.lead}`}
                            className="font-medium text-slate-900 hover:text-brand-600"
                          >
                            {call.lead_name}
                          </Link>
                        ) : (
                          <span className="font-medium text-amber-700">
                            Unknown Caller
                          </span>
                        )}
                        <p className="font-mono text-xs text-slate-500">
                          {call.normalized_phone_number}
                        </p>
                      </td>
                      <td className="px-4 py-3 text-xs text-slate-700">
                        <span className="inline-flex items-center gap-1.5">
                          {call.direction === 'INBOUND' ? (
                            <PhoneIncoming className="h-3.5 w-3.5 text-brand-600" />
                          ) : (
                            <PhoneOutgoing className="h-3.5 w-3.5 text-slate-500" />
                          )}
                          {call.direction}
                        </span>
                      </td>
                      <td className="px-4 py-3">
                        <Badge tone={STATUS_TONE[call.status] || 'neutral'}>
                          {call.status}
                        </Badge>
                      </td>
                      <td className="px-4 py-3 text-xs text-slate-600">
                        {call.representative?.full_name || 'Unassigned'}
                      </td>
                      <td className="px-4 py-3 text-xs text-slate-600">
                        {call.duration_seconds != null
                          ? `${call.duration_seconds}s`
                          : '—'}
                      </td>
                      <td className="px-5 py-3 text-right text-xs text-slate-500">
                        {new Date(call.started_at).toLocaleString()}
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>

            <div className="flex items-center justify-between border-t border-slate-100 px-5 py-3 text-xs text-slate-600">
              <span>
                Page {historyPage} of {totalPages} ({historyCount} total)
              </span>
              <div className="flex items-center gap-2">
                <button
                  type="button"
                  disabled={historyPage <= 1}
                  onClick={() => setPage((p) => Math.max(1, p - 1))}
                  className="inline-flex h-8 items-center gap-1 rounded-lg border border-slate-200 px-2.5 hover:bg-slate-50 disabled:opacity-40"
                >
                  <ChevronLeft className="h-3.5 w-3.5" />
                  Prev
                </button>
                <button
                  type="button"
                  disabled={historyPage >= totalPages}
                  onClick={() => setPage((p) => Math.min(totalPages, p + 1))}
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
    </div>
  );
}
