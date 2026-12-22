import { useCallback, useEffect, useState } from 'react';
import {
  AlertCircle,
  ArrowUpRight,
  Clock,
  Headphones,
  Loader2,
  Mail,
  MapPin,
  PhoneCall,
  PhoneIncoming,
  PhoneOff,
  PhoneOutgoing,
  UserCheck,
  UserPlus,
  XCircle,
} from 'lucide-react';
import { useDispatch, useSelector } from 'react-redux';
import { Link } from 'react-router-dom';
import { Badge } from '../components/ui/Badge';
import { Card } from '../components/ui/Card';
import { apiClient, gatewayClient } from '../services/api';
import {
  dismissScreenPop,
  fetchCallHistory,
  receiveCallEvent,
} from '../store/callsSlice';

const PRESET_NUMBERS = [
  { label: 'Demo Lead 01 (Known)', phone: '+919876500101' },
  { label: 'Demo Lead 02 (US)', phone: '+14155550202' },
  { label: 'Unknown Caller', phone: '+14155559988' },
];

const HISTORY_TABS = [
  { id: 'ALL', label: 'All', params: {} },
  { id: 'INBOUND', label: 'Incoming', params: { direction: 'INBOUND' } },
  { id: 'OUTBOUND', label: 'Outgoing', params: { direction: 'OUTBOUND' } },
  { id: 'COMPLETED', label: 'Completed', params: { status: 'COMPLETED' } },
  { id: 'MISSED', label: 'Missed', params: { status: 'MISSED' } },
  { id: 'REJECTED', label: 'Rejected', params: { status: 'REJECTED' } },
];

const STATUS_TONE = {
  RINGING: 'warning',
  ANSWERED: 'info',
  COMPLETED: 'success',
  REJECTED: 'danger',
  MISSED: 'danger',
  FAILED: 'danger',
};

function formatDuration(seconds) {
  const mins = Math.floor(seconds / 60);
  const secs = seconds % 60;
  return `${String(mins).padStart(2, '0')}:${String(secs).padStart(2, '0')}`;
}

export function CallConsolePage() {
  const dispatch = useDispatch();
  const user = useSelector((state) => state.auth.user);
  const { activeScreenPop, wsStatus, history, historyLoading, historyError } =
    useSelector((state) => state.calls);

  const [phoneNumber, setPhoneNumber] = useState(PRESET_NUMBERS[0].phone);
  const [activeTab, setActiveTab] = useState('ALL');
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState('');
  const [elapsedSeconds, setElapsedSeconds] = useState(0);

  const activeCall = activeScreenPop?.call || null;
  const activeStatus = activeCall?.status || null;
  const isRinging = activeStatus === 'RINGING';
  const isConnected = activeStatus === 'ANSWERED';
  const isInbound = activeCall?.direction !== 'OUTBOUND';

  const loadHistory = useCallback(
    (tabId) => {
      const tab = HISTORY_TABS.find((t) => t.id === tabId) || HISTORY_TABS[0];
      dispatch(fetchCallHistory({ page_size: 15, ...tab.params }));
    },
    [dispatch]
  );

  useEffect(() => {
    loadHistory(activeTab);
  }, [activeTab, loadHistory]);

  useEffect(() => {
    if (!isConnected) {
      if (!isRinging) setElapsedSeconds(0);
      return undefined;
    }
    const timer = window.setInterval(() => {
      setElapsedSeconds((prev) => prev + 1);
    }, 1000);
    return () => window.clearInterval(timer);
  }, [isConnected, isRinging]);

  async function refreshCallerCard(phone, callObj) {
    try {
      const { data } = await apiClient.get('/calls/screen-pop/lookup/', {
        params: { phone },
      });
      dispatch(
        receiveCallEvent({
          event_type: callObj.status.toLowerCase(),
          screen_pop: { ...data, call: callObj },
        })
      );
    } catch {
      // Rely on WebSocket push if lookup fails.
    }
  }

  async function triggerMockCall(direction) {
    const cleaned = phoneNumber.trim();
    if (!cleaned) {
      setError('Enter a valid phone number including country code.');
      return;
    }
    setBusy(true);
    setError('');
    setElapsedSeconds(0);
    const callId = `console-${Date.now()}`;
    const endpoint =
      direction === 'OUTBOUND'
        ? '/webhooks/mock/outgoing/'
        : '/webhooks/mock/incoming/';
    try {
      const { data } = await gatewayClient.post(endpoint, {
        call_id: callId,
        phone_number: cleaned,
        representative_email: user?.email,
        metadata: { source: 'sales_call_console' },
      });
      await refreshCallerCard(cleaned, {
        id: data.django?.call_log_id,
        provider: 'mock',
        provider_call_id: callId,
        direction,
        status: 'RINGING',
      });
      loadHistory(activeTab);
    } catch (err) {
      setError(
        err.response?.data?.detail ||
          'Unable to reach FastAPI mock call gateway (port 8001).'
      );
    } finally {
      setBusy(false);
    }
  }

  async function sendCallAction(eventType, nextStatus) {
    if (!activeCall) return;
    setBusy(true);
    setError('');
    const targetPhone =
      activeScreenPop?.phone_number && !activeScreenPop.phone_number.includes('*')
        ? activeScreenPop.phone_number
        : phoneNumber.trim();

    try {
      await gatewayClient.post('/webhooks/mock/events/', {
        call_id: activeCall.provider_call_id,
        phone_number: targetPhone,
        representative_email: user?.email,
        direction:
          activeCall.direction === 'OUTBOUND' ? 'outbound' : 'inbound',
        event_type: eventType,
        duration_seconds:
          eventType === 'call_completed' ? elapsedSeconds : null,
      });
      dispatch(
        receiveCallEvent({
          event_type: eventType,
          screen_pop: {
            ...activeScreenPop,
            call: {
              ...activeCall,
              status: nextStatus,
              duration_seconds:
                eventType === 'call_completed'
                  ? elapsedSeconds
                  : activeCall.duration_seconds,
            },
          },
        })
      );
      loadHistory(activeTab);
    } catch (err) {
      setError(
        err.response?.data?.detail || 'Failed to send call control event.'
      );
    } finally {
      setBusy(false);
    }
  }

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-start justify-between gap-4">
        <div>
          <h1 className="text-xl font-semibold tracking-tight text-slate-900">
            Sales Call Console
          </h1>
          <p className="mt-1 text-sm text-slate-600">
            Interactive mock calling workspace connected to FastAPI → Django →
            PostgreSQL → Redis Channels.
          </p>
        </div>
        <div className="flex items-center gap-2">
          <Badge tone="warning">Mock Calling Mode</Badge>
          <Badge tone={wsStatus === 'connected' ? 'success' : 'neutral'}>
            WS: {wsStatus}
          </Badge>
        </div>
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

      <div className="grid gap-6 lg:grid-cols-5">
        <div className="space-y-6 lg:col-span-3">
          <Card className="p-5 space-y-4">
            <div className="flex items-center gap-2">
              <Headphones className="h-4 w-4 text-slate-500" />
              <h2 className="text-sm font-semibold text-slate-900">
                Mock Dialer Controls
              </h2>
            </div>

            <div className="flex flex-wrap gap-2">
              {PRESET_NUMBERS.map((preset) => (
                <button
                  key={preset.phone}
                  type="button"
                  onClick={() => setPhoneNumber(preset.phone)}
                  className={`rounded-lg border px-2.5 py-1.5 text-xs font-medium transition-colors ${
                    phoneNumber === preset.phone
                      ? 'border-brand-500 bg-brand-50 text-brand-700'
                      : 'border-slate-200 bg-slate-50 text-slate-700 hover:bg-slate-100'
                  }`}
                >
                  {preset.label}
                </button>
              ))}
            </div>

            <div className="flex flex-wrap items-center gap-3">
              <input
                type="tel"
                aria-label="Phone number"
                value={phoneNumber}
                onChange={(e) => setPhoneNumber(e.target.value)}
                placeholder="+14155550199"
                className="h-10 min-w-[210px] flex-1 rounded-lg border border-slate-200 px-3 font-mono text-sm focus:border-brand-500 focus:outline-none focus:ring-2 focus:ring-brand-500/15"
              />
              <button
                type="button"
                disabled={busy || isConnected}
                onClick={() => triggerMockCall('OUTBOUND')}
                className="inline-flex h-10 items-center gap-2 rounded-lg bg-brand-600 px-4 text-sm font-medium text-white hover:bg-brand-700 disabled:opacity-50"
              >
                <PhoneOutgoing className="h-4 w-4" />
                <span>Call</span>
              </button>
              <button
                type="button"
                disabled={busy || isConnected}
                onClick={() => triggerMockCall('INBOUND')}
                className="inline-flex h-10 items-center gap-2 rounded-lg border border-slate-200 bg-white px-4 text-sm font-medium text-slate-700 hover:bg-slate-50 disabled:opacity-50"
              >
                <PhoneIncoming className="h-4 w-4" />
                <span>Simulate Incoming</span>
              </button>
            </div>
          </Card>

          <Card className="p-5 space-y-4">
            <div className="flex items-center justify-between">
              <h2 className="text-sm font-semibold text-slate-900">
                Active Call Status
              </h2>
              {activeStatus && (
                <Badge tone={STATUS_TONE[activeStatus] || 'neutral'}>
                  {activeStatus}
                </Badge>
              )}
            </div>

            {!activeScreenPop ? (
              <div className="flex flex-col items-center justify-center rounded-lg border border-dashed border-slate-200 py-10 text-center">
                <PhoneCall className="h-7 w-7 text-slate-300" />
                <p className="mt-2 text-sm font-medium text-slate-700">
                  No active call
                </p>
                <p className="text-xs text-slate-500">
                  Start an outgoing mock call or simulate an incoming call above.
                </p>
              </div>
            ) : (
              <div className="space-y-4">
                <div className="flex flex-wrap items-center justify-between gap-4 rounded-lg border border-slate-100 bg-slate-50 p-4">
                  <div>
                    <p className="text-xs font-medium uppercase tracking-wide text-slate-500">
                      {isInbound ? 'Incoming Call' : 'Outgoing Call'}
                    </p>
                    <p className="mt-1 text-lg font-semibold text-slate-900">
                      {activeScreenPop.caller_name}
                    </p>
                    <p className="font-mono text-xs text-slate-600">
                      {activeScreenPop.phone_number}
                    </p>
                  </div>

                  <div className="flex items-center gap-1.5 rounded-lg border border-slate-200 bg-white px-3 py-2 font-mono text-sm font-semibold text-slate-800">
                    <Clock className="h-4 w-4 text-slate-400" />
                    <span>{formatDuration(elapsedSeconds)}</span>
                  </div>
                </div>

                <div className="flex flex-wrap items-center gap-2">
                  {isRinging && isInbound && (
                    <>
                      <button
                        type="button"
                        disabled={busy}
                        onClick={() =>
                          sendCallAction('call_answered', 'ANSWERED')
                        }
                        className="inline-flex h-9 items-center gap-1.5 rounded-lg bg-emerald-600 px-4 text-sm font-medium text-white hover:bg-emerald-700 disabled:opacity-50"
                      >
                        <PhoneCall className="h-4 w-4" />
                        Accept
                      </button>
                      <button
                        type="button"
                        disabled={busy}
                        onClick={() =>
                          sendCallAction('call_rejected', 'REJECTED')
                        }
                        className="inline-flex h-9 items-center gap-1.5 rounded-lg bg-rose-600 px-4 text-sm font-medium text-white hover:bg-rose-700 disabled:opacity-50"
                      >
                        <XCircle className="h-4 w-4" />
                        Reject
                      </button>
                    </>
                  )}

                  {(isConnected || (isRinging && !isInbound)) && (
                    <button
                      type="button"
                      disabled={busy}
                      onClick={() =>
                        sendCallAction('call_completed', 'COMPLETED')
                      }
                      className="inline-flex h-9 items-center gap-1.5 rounded-lg bg-rose-600 px-4 text-sm font-medium text-white hover:bg-rose-700 disabled:opacity-50"
                    >
                      <PhoneOff className="h-4 w-4" />
                      Hang Up
                    </button>
                  )}

                  {!isRinging && !isConnected && (
                    <button
                      type="button"
                      onClick={() => dispatch(dismissScreenPop())}
                      className="inline-flex h-9 items-center rounded-lg border border-slate-200 px-4 text-sm font-medium text-slate-700 hover:bg-slate-50"
                    >
                      Clear
                    </button>
                  )}
                </div>
              </div>
            )}
          </Card>
        </div>

        <Card className="p-5 lg:col-span-2 space-y-4">
          <div className="flex items-center justify-between">
            <h2 className="text-sm font-semibold text-slate-900">
              Customer Details
            </h2>
            {activeScreenPop?.caller_type === 'NEW_CALLER' && (
              <Badge tone="warning">NEW CALLER</Badge>
            )}
          </div>

          {!activeScreenPop ? (
            <p className="py-10 text-center text-xs text-slate-500">
              Caller context appears here during incoming and active calls.
            </p>
          ) : activeScreenPop.caller_type === 'NEW_CALLER' ? (
            <div className="flex items-start gap-2.5 rounded-lg border border-amber-200 bg-amber-50 p-3.5 text-xs text-amber-800">
              <UserPlus className="mt-0.5 h-4 w-4 shrink-0" />
              <span>
                No matching CRM lead exists for{' '}
                <strong className="font-mono">
                  {activeScreenPop.phone_number}
                </strong>
                .
              </span>
            </div>
          ) : (
            <div className="space-y-3 text-sm">
              <div>
                <p className="text-base font-semibold text-slate-900">
                  {activeScreenPop.caller_name}
                </p>
                <p className="font-mono text-xs text-slate-600">
                  {activeScreenPop.phone_number}
                </p>
              </div>

              <div className="space-y-2 border-t border-slate-100 pt-3 text-xs text-slate-700">
                {activeScreenPop.email && (
                  <div className="flex items-center gap-2">
                    <Mail className="h-3.5 w-3.5 text-slate-400" />
                    <span>{activeScreenPop.email}</span>
                  </div>
                )}
                {activeScreenPop.location && (
                  <div className="flex items-center gap-2">
                    <MapPin className="h-3.5 w-3.5 text-slate-400" />
                    <span>{activeScreenPop.location}</span>
                  </div>
                )}
                <div className="flex items-center gap-2">
                  <UserCheck className="h-3.5 w-3.5 text-slate-400" />
                  <span>
                    Rep: {activeScreenPop.assigned_rep_name || 'Unassigned'}
                  </span>
                </div>
                {activeScreenPop.pipeline_name && (
                  <p>
                    Source:{' '}
                    <span className="font-medium">
                      {activeScreenPop.pipeline_name}
                    </span>
                  </p>
                )}
                {activeScreenPop.lead_status && (
                  <p>
                    Status:{' '}
                    <span className="font-medium">
                      {activeScreenPop.lead_status}
                    </span>
                  </p>
                )}
              </div>

              {activeScreenPop.notes && (
                <div className="rounded-lg border border-slate-100 bg-slate-50 p-3 text-xs text-slate-600">
                  {activeScreenPop.notes}
                </div>
              )}

              {activeScreenPop.can_view_lead && activeScreenPop.lead_id && (
                <Link
                  to={`/leads/${activeScreenPop.lead_id}`}
                  className="inline-flex h-8 items-center gap-1 rounded-lg bg-brand-600 px-3 text-xs font-medium text-white hover:bg-brand-700"
                >
                  Open Lead Profile
                  <ArrowUpRight className="h-3.5 w-3.5" />
                </Link>
              )}
            </div>
          )}
        </Card>
      </div>

      <Card className="overflow-hidden">
        <div className="flex flex-wrap items-center justify-between gap-3 border-b border-slate-100 px-5 py-3">
          <h2 className="text-sm font-semibold text-slate-900">Call History</h2>
          <div className="flex flex-wrap gap-1.5">
            {HISTORY_TABS.map((tab) => (
              <button
                key={tab.id}
                type="button"
                onClick={() => setActiveTab(tab.id)}
                className={`rounded-md px-2.5 py-1 text-xs font-medium transition-colors ${
                  activeTab === tab.id
                    ? 'bg-navy-900 text-white'
                    : 'bg-slate-100 text-slate-600 hover:bg-slate-200'
                }`}
              >
                {tab.label}
              </button>
            ))}
          </div>
        </div>

        {historyLoading ? (
          <div className="flex items-center justify-center gap-2 py-10 text-sm text-slate-500">
            <Loader2 className="h-4 w-4 animate-spin" />
            <span>Loading calls...</span>
          </div>
        ) : historyError ? (
          <p className="py-10 text-center text-sm text-rose-600">
            {historyError}
          </p>
        ) : history.length === 0 ? (
          <p className="py-10 text-center text-sm text-slate-500">
            No call records match this filter.
          </p>
        ) : (
          <div className="overflow-x-auto">
            <table className="w-full min-w-[680px] text-left text-xs">
              <thead>
                <tr className="border-b border-slate-100 bg-slate-50/70 text-[11px] font-semibold uppercase tracking-wider text-slate-500">
                  <th className="px-5 py-2.5">Caller</th>
                  <th className="px-4 py-2.5">Direction</th>
                  <th className="px-4 py-2.5">Status</th>
                  <th className="px-4 py-2.5">Representative</th>
                  <th className="px-4 py-2.5">Duration</th>
                  <th className="px-5 py-2.5 text-right">Started</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-100">
                {history.map((call) => (
                  <tr key={call.id} className="hover:bg-slate-50/70">
                    <td className="px-5 py-2.5">
                      <p className="font-medium text-slate-900">
                        {call.lead_name || 'Unknown Caller'}
                      </p>
                      <p className="font-mono text-[11px] text-slate-500">
                        {call.normalized_phone_number}
                      </p>
                    </td>
                    <td className="px-4 py-2.5 text-slate-600">
                      {call.direction}
                    </td>
                    <td className="px-4 py-2.5">
                      <Badge tone={STATUS_TONE[call.status] || 'neutral'}>
                        {call.status}
                      </Badge>
                    </td>
                    <td className="px-4 py-2.5 text-slate-600">
                      {call.representative?.full_name || 'Unassigned'}
                    </td>
                    <td className="px-4 py-2.5 text-slate-600">
                      {call.duration_seconds != null
                        ? `${call.duration_seconds}s`
                        : '—'}
                    </td>
                    <td className="px-5 py-2.5 text-right text-slate-500">
                      {new Date(call.started_at).toLocaleString()}
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </Card>
    </div>
  );
}
