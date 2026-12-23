import { useEffect, useMemo, useState } from 'react';
import {
  AlertCircle,
  CheckCircle2,
  Database,
  Loader2,
  PhoneIncoming,
  Radio,
  UserPlus,
  Users,
} from 'lucide-react';
import { useDispatch, useSelector } from 'react-redux';
import { Badge } from '../components/ui/Badge';
import { Card } from '../components/ui/Card';
import { apiClient, gatewayClient } from '../services/api';
import { fetchCallHistory, receiveCallEvent } from '../store/callsSlice';

export function CallSimulatorPage() {
  const dispatch = useDispatch();
  const wsStatus = useSelector((state) => state.calls.wsStatus);

  const [mode, setMode] = useState('existing'); // 'existing' | 'unknown'
  const [pipelines, setPipelines] = useState([]);
  const [pipelineFilter, setPipelineFilter] = useState('');
  const [leads, setLeads] = useState([]);
  const [selectedLeadId, setSelectedLeadId] = useState('');
  const [unknownPhone, setUnknownPhone] = useState('');

  const [loadingPipelines, setLoadingPipelines] = useState(true);
  const [loadingLeads, setLoadingLeads] = useState(true);
  const [submitting, setSubmitting] = useState(false);
  const [error, setError] = useState('');
  const [result, setResult] = useState(null);

  useEffect(() => {
    let active = true;
    setLoadingPipelines(true);
    apiClient
      .get('/pipelines/', { params: { page_size: 100 } })
      .then(({ data }) => {
        if (!active) return;
        const rows = Array.isArray(data) ? data : data.results || [];
        setPipelines(rows);
      })
      .catch(() => {
        if (active) setPipelines([]);
      })
      .finally(() => {
        if (active) setLoadingPipelines(false);
      });
    return () => {
      active = false;
    };
  }, []);

  useEffect(() => {
    let active = true;
    setLoadingLeads(true);
    const params = pipelineFilter ? { pipeline: pipelineFilter } : {};
    apiClient
      .get('/calls/simulator/leads/', { params })
      .then(({ data }) => {
        if (!active) return;
        const rows = data.leads || [];
        setLeads(rows);
        setSelectedLeadId((prev) =>
          rows.some((lead) => lead.id === prev) ? prev : rows[0]?.id || ''
        );
      })
      .catch((err) => {
        if (!active) return;
        setLeads([]);
        setSelectedLeadId('');
        setError(
          err.response?.data?.detail ||
            'Unable to load database leads for simulation.'
        );
      })
      .finally(() => {
        if (active) setLoadingLeads(false);
      });
    return () => {
      active = false;
    };
  }, [pipelineFilter]);

  const selectedLead = useMemo(
    () => leads.find((lead) => lead.id === selectedLeadId) || null,
    [leads, selectedLeadId]
  );

  async function handleSimulateIncoming() {
    setError('');
    setResult(null);

    const targetPhone =
      mode === 'existing'
        ? selectedLead?.phone_number?.trim() || ''
        : unknownPhone.trim();

    if (!targetPhone) {
      setError(
        mode === 'existing'
          ? 'Select an existing database lead first.'
          : 'Enter a valid international phone number (e.g. +14155559988).'
      );
      return;
    }

    setSubmitting(true);
    const callId = `sim-${Date.now()}`;

    try {
      // IMPORTANT: Do NOT send the selected pipeline as source of truth.
      // Caller identification and pipeline attribution always happen server-side
      // by matching phone_number against PostgreSQL.
      const { data } = await gatewayClient.post('/webhooks/mock/incoming/', {
        call_id: callId,
        phone_number: targetPhone,
        metadata: { source: 'call_simulator' },
      });

      const callObj = {
        id: data.django?.call_log_id,
        provider: 'mock',
        provider_call_id: callId,
        direction: 'INBOUND',
        status: data.django?.status || 'RINGING',
        routing_stage: data.django?.routing_stage || 'PRIMARY',
      };

      let lookupData = null;
      try {
        const lookup = await apiClient.get('/calls/screen-pop/lookup/', {
          params: { phone: targetPhone },
        });
        lookupData = lookup.data;
        dispatch(
          receiveCallEvent({
            event_type: 'incoming_call',
            screen_pop: { ...lookup.data, call: callObj },
          })
        );
      } catch {
        // Real-time WebSocket event still handles screen-pop updates.
      }

      dispatch(fetchCallHistory({ page_size: 15 }));
      setResult({
        callId,
        phone: targetPhone,
        routingStage: data.django?.routing_stage || 'PRIMARY',
        matched: lookupData?.matched ?? Boolean(data.django?.matched_lead_id),
        callerName: lookupData?.caller_name || (mode === 'existing' ? selectedLead?.full_name : 'Unknown Caller'),
        callerType: lookupData?.caller_type || (data.django?.matched_lead_id ? 'KNOWN_LEAD' : 'NEW_CALLER'),
        pipelineName: lookupData?.pipeline_name || null,
        pipelineSource: lookupData?.pipeline_source || null,
      });
    } catch (err) {
      setError(
        err.response?.data?.detail ||
          'Call gateway rejected the simulated incoming call.'
      );
    } finally {
      setSubmitting(false);
    }
  }

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-start justify-between gap-4">
        <div>
          <h1 className="text-xl font-semibold tracking-tight text-slate-900">
            Call Simulator
          </h1>
          <p className="mt-1 text-sm text-slate-600">
            Test the full incoming call pipeline (FastAPI → Django → PostgreSQL
            → Redis Channels → React) using real database records or unknown
            numbers.
          </p>
        </div>
        <div className="flex items-center gap-2">
          <Badge tone="warning">Testing Utility</Badge>
          <Badge tone={wsStatus === 'connected' ? 'success' : 'neutral'}>
            WS: {wsStatus}
          </Badge>
        </div>
      </div>

      <div className="inline-flex rounded-lg border border-slate-200 bg-white p-1">
        <button
          type="button"
          onClick={() => {
            setMode('existing');
            setError('');
            setResult(null);
          }}
          className={`inline-flex items-center gap-2 rounded-md px-3.5 py-2 text-xs font-medium transition-colors ${
            mode === 'existing'
              ? 'bg-navy-900 text-white'
              : 'text-slate-600 hover:bg-slate-50'
          }`}
        >
          <Database className="h-3.5 w-3.5" />
          Existing Lead
        </button>
        <button
          type="button"
          onClick={() => {
            setMode('unknown');
            setError('');
            setResult(null);
          }}
          className={`inline-flex items-center gap-2 rounded-md px-3.5 py-2 text-xs font-medium transition-colors ${
            mode === 'unknown'
              ? 'bg-navy-900 text-white'
              : 'text-slate-600 hover:bg-slate-50'
          }`}
        >
          <UserPlus className="h-3.5 w-3.5" />
          Unknown Caller
        </button>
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

      {result && (
        <div className="flex items-start gap-3 rounded-lg border border-emerald-200 bg-emerald-50 px-4 py-3 text-sm text-emerald-800">
          <CheckCircle2 className="mt-0.5 h-4 w-4 shrink-0" />
          <div className="space-y-1">
            <p className="font-medium">
              Simulated incoming call dispatched ({result.callId})
            </p>
            <p className="text-xs text-emerald-700">
              Caller:{' '}
              <span className="font-semibold">
                {result.callerType === 'NEW_CALLER'
                  ? 'NEW (Unmatched Caller)'
                  : result.callerName}
              </span>{' '}
              • <span className="font-mono">{result.phone}</span> • Routing:{' '}
              {result.routingStage}
              {result.pipelineName
                ? ` • Matched DB Pipeline: ${result.pipelineName}`
                : ''}
            </p>
          </div>
        </div>
      )}

      <div className="grid gap-6 lg:grid-cols-5">
        <Card className="p-5 lg:col-span-3 space-y-5">
          {mode === 'existing' ? (
            <>
              <div className="flex items-center gap-2">
                <Users className="h-4 w-4 text-slate-500" />
                <h2 className="text-sm font-semibold text-slate-900">
                  Mode A: Existing PostgreSQL Lead
                </h2>
              </div>

              <div>
                <label
                  htmlFor="simulator-pipeline-filter"
                  className="mb-1.5 block text-xs font-medium text-slate-600"
                >
                  Filter by Pipeline (search helper only)
                </label>
                <select
                  id="simulator-pipeline-filter"
                  value={pipelineFilter}
                  disabled={loadingPipelines}
                  onChange={(e) => setPipelineFilter(e.target.value)}
                  className="h-10 w-full rounded-lg border border-slate-200 bg-white px-3 text-sm text-slate-800 focus:border-brand-500 focus:outline-none"
                >
                  <option value="">All database pipelines</option>
                  {pipelines.map((pipeline) => (
                    <option key={pipeline.id} value={pipeline.id}>
                      {pipeline.name} ({pipeline.source_type})
                    </option>
                  ))}
                </select>
                <p className="mt-1 text-[11px] text-slate-500">
                  The pipeline filter is never sent in the call event; caller
                  identification always matches by phone number in PostgreSQL.
                </p>
              </div>

              <div>
                <label
                  htmlFor="simulator-lead-select"
                  className="mb-1.5 block text-xs font-medium text-slate-600"
                >
                  Select Lead
                </label>
                {loadingLeads ? (
                  <div className="flex items-center gap-2 rounded-lg border border-slate-200 px-3 py-2.5 text-xs text-slate-500">
                    <Loader2 className="h-3.5 w-3.5 animate-spin" />
                    Loading database leads...
                  </div>
                ) : leads.length === 0 ? (
                  <div className="rounded-lg border border-dashed border-slate-200 px-4 py-6 text-center text-xs text-slate-500">
                    No active leads found for the selected pipeline.
                  </div>
                ) : (
                  <select
                    id="simulator-lead-select"
                    value={selectedLeadId}
                    onChange={(e) => setSelectedLeadId(e.target.value)}
                    className="h-10 w-full rounded-lg border border-slate-200 bg-white px-3 text-sm text-slate-800 focus:border-brand-500 focus:outline-none"
                  >
                    {leads.map((lead) => (
                      <option key={lead.id} value={lead.id}>
                        {lead.full_name} — {lead.phone_number}
                      </option>
                    ))}
                  </select>
                )}
              </div>

              {selectedLead && (
                <div className="rounded-lg border border-slate-100 bg-slate-50 p-4 text-xs text-slate-700 space-y-1.5">
                  <div className="flex items-center justify-between gap-2">
                    <p className="text-sm font-semibold text-slate-900">
                      {selectedLead.full_name}
                    </p>
                    <Badge tone="info">{selectedLead.status}</Badge>
                  </div>
                  <p className="font-mono text-slate-600">
                    {selectedLead.phone_number}
                  </p>
                  <p>
                    DB Pipeline:{' '}
                    <span className="font-medium">
                      {selectedLead.pipeline_name || 'Unassigned'}
                    </span>
                    {selectedLead.pipeline_source
                      ? ` (${selectedLead.pipeline_source})`
                      : ''}
                  </p>
                  <p>
                    Assigned Rep:{' '}
                    <span className="font-medium">
                      {selectedLead.assigned_rep_name || 'Unassigned'}
                    </span>
                  </p>
                  {selectedLead.location && (
                    <p>Location: {selectedLead.location}</p>
                  )}
                </div>
              )}
            </>
          ) : (
            <>
              <div className="flex items-center gap-2">
                <UserPlus className="h-4 w-4 text-slate-500" />
                <h2 className="text-sm font-semibold text-slate-900">
                  Mode B: Unknown Caller
                </h2>
              </div>

              <div>
                <label
                  htmlFor="simulator-unknown-phone"
                  className="mb-1.5 block text-xs font-medium text-slate-600"
                >
                  Incoming Phone Number (E.164 international format)
                </label>
                <input
                  id="simulator-unknown-phone"
                  type="tel"
                  value={unknownPhone}
                  onChange={(e) => setUnknownPhone(e.target.value)}
                  placeholder="e.g. +14155559988"
                  className="h-10 w-full rounded-lg border border-slate-200 px-3 font-mono text-sm focus:border-brand-500 focus:outline-none focus:ring-2 focus:ring-brand-500/15"
                />
                <p className="mt-1.5 text-[11px] text-slate-500">
                  No lead is automatically created. If no matching record exists
                  in PostgreSQL, the screen-pop displays a <strong className="font-semibold">NEW</strong> indicator.
                </p>
              </div>
            </>
          )}

          <div className="pt-1">
            <button
              type="button"
              disabled={
                submitting ||
                (mode === 'existing' ? !selectedLead : !unknownPhone.trim())
              }
              onClick={handleSimulateIncoming}
              className="inline-flex h-10 items-center gap-2 rounded-lg bg-brand-600 px-5 text-sm font-medium text-white hover:bg-brand-700 disabled:opacity-50"
            >
              {submitting ? (
                <Loader2 className="h-4 w-4 animate-spin" />
              ) : (
                <PhoneIncoming className="h-4 w-4" />
              )}
              <span>Simulate Incoming Call</span>
            </button>
          </div>
        </Card>

        <Card className="p-5 lg:col-span-2 space-y-3">
          <div className="flex items-center gap-2">
            <Radio className="h-4 w-4 text-brand-600" />
            <h2 className="text-sm font-semibold text-slate-900">
              Pipeline Flow
            </h2>
          </div>
          <ol className="space-y-2.5 text-xs text-slate-600">
            <li className="rounded-lg border border-slate-100 bg-slate-50 px-3 py-2">
              <span className="font-semibold text-slate-800">1. FastAPI Gateway</span>
              <p>Validates phone format &amp; normalizes the incoming event.</p>
            </li>
            <li className="rounded-lg border border-slate-100 bg-slate-50 px-3 py-2">
              <span className="font-semibold text-slate-800">2. Django + PostgreSQL</span>
              <p>Matches caller strictly by normalized phone number and routes to the assigned rep.</p>
            </li>
            <li className="rounded-lg border border-slate-100 bg-slate-50 px-3 py-2">
              <span className="font-semibold text-slate-800">3. Redis Channels</span>
              <p>Delivers authorized real-time screen-pop events over WebSocket.</p>
            </li>
            <li className="rounded-lg border border-slate-100 bg-slate-50 px-3 py-2">
              <span className="font-semibold text-slate-800">4. Sales Call Console</span>
              <p>Sales reps accept, reject, or end calls without simulator controls.</p>
            </li>
          </ol>
        </Card>
      </div>
    </div>
  );
}
