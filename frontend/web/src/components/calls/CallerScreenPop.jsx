import {
  ArrowUpRight,
  MapPin,
  PhoneCall,
  PhoneIncoming,
  PhoneOff,
  PhoneOutgoing,
  UserCheck,
  UserPlus,
  X,
  XCircle,
} from 'lucide-react';
import { useState } from 'react';
import { useDispatch, useSelector } from 'react-redux';
import { Link } from 'react-router-dom';
import { apiClient } from '../../services/api';
import {
  dismissScreenPop,
  handleCallClaimed,
  handleCallEnded,
} from '../../store/callsSlice';
import { Badge } from '../ui/Badge';
import { CreateLeadFromCallModal } from './CreateLeadFromCallModal';

const STATUS_TONE = {
  RINGING: 'warning',
  ANSWERED: 'info',
  COMPLETED: 'success',
  REJECTED: 'danger',
  FAILED: 'danger',
  MISSED: 'danger',
  BUSY: 'warning',
  CANCELLED: 'neutral',
};

export function CallerScreenPop() {
  const dispatch = useDispatch();
  const screenPop = useSelector((state) => state.calls.activeScreenPop);
  const [busy, setBusy] = useState(false);
  const [createLeadOpen, setCreateLeadOpen] = useState(false);

  if (!screenPop) return null;

  const isNewCaller = screenPop.caller_type === 'NEW_CALLER';
  const callObj = screenPop.call;
  const isInbound = callObj?.direction !== 'OUTBOUND';
  const callStatus = callObj?.status || 'RINGING';
  const isRinging = callStatus === 'RINGING';
  const isActive = callStatus === 'ANSWERED';
  const statusTone = STATUS_TONE[callStatus] || 'neutral';

  async function handleAccept() {
    if (!callObj?.id) return;
    setBusy(true);
    try {
      const { data } = await apiClient.post(`/calls/${callObj.id}/accept/`);
      dispatch(
        handleCallClaimed({
          call_log_id: callObj.id,
          keep_active: true,
          screen_pop: data.screen_pop,
        })
      );
    } catch {
      dispatch(dismissScreenPop());
    } finally {
      setBusy(false);
    }
  }

  async function handleReject() {
    if (!callObj?.id) return;
    setBusy(true);
    try {
      await apiClient.post(`/calls/${callObj.id}/reject/`);
    } finally {
      dispatch(handleCallEnded({ call_log_id: callObj.id }));
      setBusy(false);
    }
  }

  async function handleEnd() {
    if (!callObj?.id) return;
    setBusy(true);
    try {
      await apiClient.post(`/calls/${callObj.id}/end/`);
    } finally {
      dispatch(handleCallEnded({ call_log_id: callObj.id }));
      setBusy(false);
    }
  }

  return (
    <aside
      aria-label="Caller Screen-Pop"
      role="status"
      aria-live="polite"
      className="fixed bottom-5 right-5 z-50 w-[370px] max-w-[calc(100vw-2rem)] overflow-hidden rounded-xl border border-slate-200 bg-white shadow-elevated"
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
              {isActive
                ? 'Active Call'
                : isInbound
                  ? 'Incoming Call'
                  : 'Outgoing Call'}
            </p>
            <p className="text-[11px] text-slate-300">
              {callObj?.routing_stage || 'PRIMARY'} • {callStatus}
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
                {screenPop.pipeline_source ? ` (${screenPop.pipeline_source})` : ''}
              </p>
            )}
            {screenPop.can_view_lead && (
              <p className="text-[11px] text-slate-500">
                Prior calls: {screenPop.incoming_call_count ?? 0} inbound •{' '}
                {screenPop.outgoing_call_count ?? 0} outbound
              </p>
            )}
            {screenPop.previous_incoming_handlers?.length > 0 && (
              <p className="text-[11px] text-slate-500">
                Inbound handlers: {screenPop.previous_incoming_handlers.join(', ')}
              </p>
            )}
            {screenPop.previous_outgoing_handlers?.length > 0 && (
              <p className="text-[11px] text-slate-500">
                Outbound handlers: {screenPop.previous_outgoing_handlers.join(', ')}
              </p>
            )}
            {screenPop.recent_call_summary && (
              <p className="border-t border-slate-200 pt-1.5 text-[11px] text-slate-500">
                Last call: {screenPop.recent_call_summary}
              </p>
            )}
            {screenPop.notes && (
              <p className="border-t border-slate-200 pt-1.5 text-[11px] text-slate-600 line-clamp-2">
                {screenPop.notes}
              </p>
            )}
            {screenPop.recent_activities?.length > 0 && (
              <div className="space-y-1 border-t border-slate-200 pt-1.5">
                <p className="text-[10px] font-semibold uppercase tracking-wide text-slate-500">
                  Pipeline History
                </p>
                {screenPop.recent_activities.slice(0, 3).map((act) => (
                  <div key={act.id} className="text-[11px] text-slate-600">
                    <span className="font-medium text-slate-800">
                      {act.activity_type}:
                    </span>{' '}
                    <span>{act.description}</span>
                    <span className="block text-[10px] text-slate-400">
                      {act.performed_by_name ? `${act.performed_by_name} • ` : ''}
                      {new Date(act.created_at).toLocaleString()}
                    </span>
                  </div>
                ))}
              </div>
            )}
          </div>
        )}

        <div className="flex flex-wrap items-center justify-end gap-2 pt-1">
          {isRinging && isInbound && callObj?.id && (
            <>
              <button
                type="button"
                disabled={busy}
                onClick={handleAccept}
                className="inline-flex h-8 items-center gap-1 rounded-lg bg-emerald-600 px-3 text-xs font-medium text-white hover:bg-emerald-700 disabled:opacity-50"
              >
                <PhoneCall className="h-3.5 w-3.5" />
                Accept
              </button>
              <button
                type="button"
                disabled={busy}
                onClick={handleReject}
                className="inline-flex h-8 items-center gap-1 rounded-lg bg-rose-600 px-3 text-xs font-medium text-white hover:bg-rose-700 disabled:opacity-50"
              >
                <XCircle className="h-3.5 w-3.5" />
                Reject
              </button>
            </>
          )}

          {isActive && callObj?.id && (
            <button
              type="button"
              disabled={busy}
              onClick={handleEnd}
              className="inline-flex h-8 items-center gap-1 rounded-lg bg-rose-600 px-3 text-xs font-medium text-white hover:bg-rose-700 disabled:opacity-50"
            >
              <PhoneOff className="h-3.5 w-3.5" />
              End Call
            </button>
          )}

          {!isRinging && !isActive && (
            <button
              type="button"
              onClick={() => dispatch(dismissScreenPop())}
              className="h-8 rounded-lg border border-slate-200 px-3 text-xs font-medium text-slate-700 hover:bg-slate-50"
            >
              Dismiss
            </button>
          )}

          {isNewCaller && callObj?.id && (
            <button
              type="button"
              onClick={() => setCreateLeadOpen(true)}
              className="inline-flex h-8 items-center gap-1 rounded-lg bg-brand-600 px-3 text-xs font-medium text-white hover:bg-brand-700"
            >
              <UserPlus className="h-3.5 w-3.5" />
              Create Lead
            </button>
          )}

          {screenPop.can_view_lead && screenPop.lead_id && (
            <Link
              to={`/leads/${screenPop.lead_id}`}
              className="inline-flex h-8 items-center gap-1 rounded-lg bg-brand-600 px-3 text-xs font-medium text-white hover:bg-brand-700"
            >
              <span>Open Lead</span>
              <ArrowUpRight className="h-3.5 w-3.5" />
            </Link>
          )}
        </div>
      </div>

      <CreateLeadFromCallModal
        open={createLeadOpen}
        callId={callObj?.id}
        phoneNumber={screenPop.phone_number}
        onClose={() => setCreateLeadOpen(false)}
      />
    </aside>
  );
}
