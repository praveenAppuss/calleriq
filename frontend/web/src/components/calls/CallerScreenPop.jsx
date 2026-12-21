import {
  ArrowUpRight,
  MapPin,
  PhoneIncoming,
  PhoneOutgoing,
  UserCheck,
  UserPlus,
  X,
} from 'lucide-react';
import { useDispatch, useSelector } from 'react-redux';
import { Link } from 'react-router-dom';
import { dismissScreenPop } from '../../store/callsSlice';
import { Badge } from '../ui/Badge';

const STATUS_TONE = {
  RINGING: 'warning',
  ANSWERED: 'info',
  COMPLETED: 'success',
  FAILED: 'danger',
  MISSED: 'danger',
  BUSY: 'warning',
  CANCELLED: 'neutral',
};

export function CallerScreenPop() {
  const dispatch = useDispatch();
  const screenPop = useSelector((state) => state.calls.activeScreenPop);

  if (!screenPop) return null;

  const isNewCaller = screenPop.caller_type === 'NEW_CALLER';
  const isInbound = screenPop.call?.direction !== 'OUTBOUND';
  const callStatus = screenPop.call?.status || 'RINGING';
  const statusTone = STATUS_TONE[callStatus] || 'neutral';

  return (
    <aside
      aria-label="Caller Screen-Pop"
      role="status"
      aria-live="polite"
      className="fixed bottom-5 right-5 z-50 w-[360px] max-w-[calc(100vw-2rem)] overflow-hidden rounded-xl border border-slate-200 bg-white shadow-elevated"
    >
      <div className="flex items-center justify-between bg-navy-900 px-4 py-3 text-white">
        <div className="flex items-center gap-2">
          <div className="flex h-7 w-7 items-center justify-center rounded-lg bg-brand-600">
            {isInbound ? (
              <PhoneIncoming className="h-3.5 w-3.5" />
            ) : (
              <PhoneOutgoing className="h-3.5 w-3.5" />
            )}
          </div>
          <div>
            <p className="text-xs font-semibold tracking-tight">
              {isInbound ? 'Incoming Call' : 'Outgoing Call'}
            </p>
            <p className="text-[11px] text-slate-300">
              {screenPop.call?.provider || 'telephony'} • {callStatus}
            </p>
          </div>
        </div>

        <button
          type="button"
          onClick={() => dispatch(dismissScreenPop())}
          className="rounded-md p-1 text-slate-300 hover:bg-navy-800 hover:text-white"
          aria-label="Dismiss caller popup"
        >
          <X className="h-4 w-4" />
        </button>
      </div>

      <div className="space-y-3 p-4">
        <div className="flex items-start justify-between gap-2">
          <div className="min-w-0">
            <h3 className="truncate text-base font-semibold text-slate-900">
              {screenPop.caller_name}
            </h3>
            <p className="font-mono text-xs text-slate-600">
              {screenPop.phone_number}
            </p>
          </div>
          <div className="flex shrink-0 flex-col items-end gap-1">
            {isNewCaller ? (
              <Badge tone="warning">NEW</Badge>
            ) : (
              <Badge tone={statusTone}>{callStatus}</Badge>
            )}
          </div>
        </div>

        {isNewCaller ? (
          <div className="flex items-center gap-2 rounded-lg border border-amber-200 bg-amber-50 px-3 py-2 text-xs text-amber-800">
            <UserPlus className="h-4 w-4 shrink-0" />
            <span>No matching CRM lead found for this number.</span>
          </div>
        ) : (
          <div className="space-y-1.5 rounded-lg border border-slate-100 bg-slate-50/80 p-3 text-xs text-slate-700">
            {screenPop.location && (
              <div className="flex items-center gap-2">
                <MapPin className="h-3.5 w-3.5 text-slate-400" />
                <span>{screenPop.location}</span>
              </div>
            )}
            <div className="flex items-center gap-2">
              <UserCheck className="h-3.5 w-3.5 text-slate-400" />
              <span>Rep: {screenPop.assigned_rep_name || 'Unassigned'}</span>
            </div>
            {screenPop.pipeline_name && (
              <p className="text-slate-600">
                Pipeline:{' '}
                <span className="font-medium text-slate-800">
                  {screenPop.pipeline_name}
                </span>
              </p>
            )}
            {screenPop.lead_status && (
              <p className="text-slate-600">
                Lead Status:{' '}
                <span className="font-medium text-slate-800">
                  {screenPop.lead_status}
                </span>
              </p>
            )}
            {screenPop.recent_call_summary && (
              <p className="border-t border-slate-200 pt-1.5 text-[11px] text-slate-500">
                Last call: {screenPop.recent_call_summary}
              </p>
            )}
          </div>
        )}

        <div className="flex items-center justify-end gap-2 pt-1">
          <button
            type="button"
            onClick={() => dispatch(dismissScreenPop())}
            className="h-8 rounded-lg border border-slate-200 px-3 text-xs font-medium text-slate-700 hover:bg-slate-50"
          >
            Dismiss
          </button>
          {screenPop.can_view_lead && screenPop.lead_id && (
            <Link
              to={`/leads/${screenPop.lead_id}`}
              onClick={() => dispatch(dismissScreenPop())}
              className="inline-flex h-8 items-center gap-1 rounded-lg bg-brand-600 px-3 text-xs font-medium text-white hover:bg-brand-700"
            >
              <span>Open Lead</span>
              <ArrowUpRight className="h-3.5 w-3.5" />
            </Link>
          )}
        </div>
      </div>
    </aside>
  );
}
