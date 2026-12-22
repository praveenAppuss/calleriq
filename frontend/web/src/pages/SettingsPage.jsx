import { useEffect, useState } from 'react';
import {
  AlertCircle,
  AlertTriangle,
  CheckCircle2,
  Loader2,
  Power,
  ShieldCheck,
  Webhook,
} from 'lucide-react';
import { Badge } from '../components/ui/Badge';
import { Card } from '../components/ui/Card';
import { apiClient } from '../services/api';

const STATUS_BADGE = {
  MOCK_ACTIVE: { label: 'Mock Active', tone: 'info' },
  CONFIGURED: { label: 'Configured', tone: 'success' },
  READY_DISABLED: { label: 'Ready (Disabled)', tone: 'neutral' },
  MISSING_CREDENTIALS: { label: 'Missing Credentials', tone: 'warning' },
  NOT_IMPLEMENTED: { label: 'Not Implemented', tone: 'neutral' },
  DISABLED: { label: 'Disabled', tone: 'neutral' },
};

export function SettingsPage() {
  const [integrations, setIntegrations] = useState([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');
  const [updating, setUpdating] = useState('');

  async function loadIntegrations() {
    setLoading(true);
    setError('');
    try {
      const { data } = await apiClient.get('/calls/integrations/');
      setIntegrations(data.integrations || []);
    } catch (err) {
      setError(
        err.response?.data?.error?.message ||
          'Unable to load telephony integration settings.'
      );
    } finally {
      setLoading(false);
    }
  }

  useEffect(() => {
    loadIntegrations();
  }, []);

  async function handleToggle(item) {
    setUpdating(item.provider);
    setError('');
    try {
      const { data } = await apiClient.patch(
        `/calls/integrations/${item.provider.toLowerCase()}/`,
        { is_enabled: !item.is_enabled }
      );
      setIntegrations((prev) =>
        prev.map((row) => (row.provider === data.provider ? data : row))
      );
    } catch (err) {
      setError(
        err.response?.data?.error?.message ||
          'Unable to update integration setting.'
      );
    } finally {
      setUpdating('');
    }
  }

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-xl font-semibold tracking-tight text-slate-900">
          Telephony Integration Settings
        </h1>
        <p className="mt-1 text-sm text-slate-600">
          Admin-only provider readiness view. Credentials are read strictly from
          backend environment variables and are never sent to the browser.
        </p>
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

      <Card className="border-amber-200 bg-amber-50/70 p-4">
        <div className="flex items-start gap-3 text-sm text-amber-900">
          <AlertTriangle className="mt-0.5 h-4 w-4 shrink-0 text-amber-600" />
          <div>
            <p className="font-semibold">No external telephony provider connected</p>
            <p className="mt-0.5 text-xs text-amber-800">
              CallerIQ is currently running in Mock Development Mode. Real cloud
              telephony (Twilio, Exotel, Plivo, Vonage) or Android SIM companion
              integration remains unconfigured pending calling-setup selection.
            </p>
          </div>
        </div>
      </Card>

      {loading ? (
        <div className="flex items-center justify-center gap-2 py-16 text-sm text-slate-500">
          <Loader2 className="h-4 w-4 animate-spin" />
          <span>Loading telephony integrations...</span>
        </div>
      ) : (
        <div className="grid gap-4 lg:grid-cols-2">
          {integrations.map((item) => {
            const badge = STATUS_BADGE[item.status_label] || {
              label: item.status_label,
              tone: 'neutral',
            };
            return (
              <Card key={item.provider} className="flex flex-col justify-between p-5">
                <div className="space-y-3">
                  <div className="flex items-start justify-between gap-3">
                    <div>
                      <h2 className="text-sm font-semibold text-slate-900">
                        {item.display_name}
                      </h2>
                      <p className="text-xs text-slate-500">
                        Mode: {item.mode}
                      </p>
                    </div>
                    <Badge tone={badge.tone}>{badge.label}</Badge>
                  </div>

                  <p className="text-xs leading-relaxed text-slate-600">
                    {item.notes}
                  </p>

                  <div className="space-y-1.5 rounded-lg border border-slate-100 bg-slate-50/80 p-3 text-xs">
                    <div className="flex items-center gap-1.5 font-medium text-slate-700">
                      <Webhook className="h-3.5 w-3.5 text-slate-500" />
                      <span>Webhook path:</span>
                      <code className="font-mono text-[11px] text-slate-800">
                        {item.webhook_url_path}
                      </code>
                    </div>

                    {item.required_env_vars?.length > 0 && (
                      <div className="pt-1 text-slate-600">
                        <span className="font-medium">Credential status: </span>
                        {item.credentials_configured ? (
                          <span className="inline-flex items-center gap-1 text-emerald-700">
                            <CheckCircle2 className="h-3.5 w-3.5" />
                            All env vars present (values hidden)
                          </span>
                        ) : (
                          <span className="text-amber-800">
                            Missing env vars:{' '}
                            <code className="font-mono text-[11px]">
                              {item.missing_env_vars.join(', ')}
                            </code>
                          </span>
                        )}
                      </div>
                    )}
                  </div>
                </div>

                <div className="mt-4 flex items-center justify-between border-t border-slate-100 pt-3">
                  <span className="inline-flex items-center gap-1.5 text-[11px] text-slate-500">
                    <ShieldCheck className="h-3.5 w-3.5" />
                    Admin-only control
                  </span>

                  <button
                    type="button"
                    disabled={!item.is_implemented || updating === item.provider}
                    onClick={() => handleToggle(item)}
                    className="inline-flex h-8 items-center gap-1.5 rounded-lg border border-slate-200 bg-white px-3 text-xs font-medium text-slate-700 hover:bg-slate-50 disabled:cursor-not-allowed disabled:opacity-50"
                  >
                    <Power className="h-3.5 w-3.5" />
                    <span>
                      {!item.is_implemented
                        ? 'Unavailable'
                        : item.is_enabled
                          ? 'Disable'
                          : 'Enable'}
                    </span>
                  </button>
                </div>
              </Card>
            );
          })}
        </div>
      )}
    </div>
  );
}
