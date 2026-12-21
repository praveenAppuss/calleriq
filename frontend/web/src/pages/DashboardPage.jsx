import { useEffect, useState } from 'react';
import {
  Activity,
  AlertCircle,
  CheckCircle2,
  Kanban,
  Loader2,
  PhoneCall,
  Sparkles,
  Users,
} from 'lucide-react';
import { Link } from 'react-router-dom';
import { Badge } from '../components/ui/Badge';
import { Card } from '../components/ui/Card';
import { KpiCard } from '../components/ui/KpiCard';
import { ACTIVITY_TYPE_META, getLeadStatusMeta } from '../config/crmConstants';
import { apiClient } from '../services/api';

export function DashboardPage() {
  const [summary, setSummary] = useState(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');

  useEffect(() => {
    let active = true;
    apiClient
      .get('/dashboard/summary/')
      .then(({ data }) => {
        if (active) {
          setSummary(data);
          setError('');
        }
      })
      .catch(() => {
        if (active) setError('Unable to load dashboard summary.');
      })
      .finally(() => {
        if (active) setLoading(false);
      });
    return () => {
      active = false;
    };
  }, []);

  if (loading) {
    return (
      <div className="flex items-center justify-center gap-2 py-20 text-sm text-slate-500">
        <Loader2 className="h-4 w-4 animate-spin" />
        <span>Loading workspace metrics...</span>
      </div>
    );
  }

  if (error || !summary) {
    return (
      <Card className="p-8 text-center text-sm text-rose-600">
        <AlertCircle className="mx-auto mb-2 h-6 w-6" />
        {error || 'No dashboard data available.'}
      </Card>
    );
  }

  const maxStatusCount = Math.max(
    1,
    ...(summary.status_breakdown || []).map((row) => row.count)
  );

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-start justify-between gap-4">
        <div>
          <h1 className="text-xl font-semibold tracking-tight text-slate-900">
            Dashboard
          </h1>
          <p className="mt-1 text-sm text-slate-600">
            Role-scoped CRM overview sourced directly from CallerIQ backend.
          </p>
        </div>
        <Badge tone="success">Live Backend Data</Badge>
      </div>

      <section
        aria-label="Key metrics"
        className="grid gap-4 sm:grid-cols-2 xl:grid-cols-4"
      >
        <KpiCard
          label="Active Leads"
          value={summary.total_leads}
          caption="Excluding archived records"
          icon={Users}
        />
        <KpiCard
          label="New Leads"
          value={summary.new_leads}
          caption="Awaiting first outreach"
          icon={Sparkles}
        />
        <KpiCard
          label="Converted Leads"
          value={summary.converted_leads}
          caption="Marked as converted"
          icon={CheckCircle2}
        />
        <KpiCard
          label="Calls Logged"
          value={summary.total_calls}
          caption={`${summary.active_pipelines} active pipelines`}
          icon={PhoneCall}
        />
      </section>

      <section className="grid gap-6 lg:grid-cols-5">
        <Card className="p-5 lg:col-span-2">
          <div className="flex items-start justify-between gap-3">
            <div>
              <h2 className="text-sm font-semibold text-slate-900">
                Lead Status Breakdown
              </h2>
              <p className="mt-0.5 text-xs text-slate-500">
                Current authorized lead distribution
              </p>
            </div>
            <Kanban className="h-4 w-4 text-slate-400" />
          </div>

          <div className="mt-5 space-y-3">
            {(summary.status_breakdown || []).map((row) => {
              const meta = getLeadStatusMeta(row.status);
              const pct = Math.round((row.count / maxStatusCount) * 100);
              return (
                <div key={row.status} className="space-y-1">
                  <div className="flex items-center justify-between text-xs">
                    <span className="font-medium text-slate-700">
                      {meta.label}
                    </span>
                    <span className="text-slate-500">{row.count}</span>
                  </div>
                  <div className="h-2 w-full rounded-full bg-slate-100">
                    <div
                      className="h-2 rounded-full bg-brand-600 transition-all"
                      style={{ width: `${row.count ? Math.max(pct, 6) : 0}%` }}
                    />
                  </div>
                </div>
              );
            })}
          </div>
        </Card>

        <Card className="overflow-hidden lg:col-span-3">
          <div className="flex items-center justify-between border-b border-slate-100 px-5 py-4">
            <div className="flex items-center gap-2">
              <Activity className="h-4 w-4 text-slate-500" />
              <h2 className="text-sm font-semibold text-slate-900">
                Recent Activities
              </h2>
            </div>
            <Link
              to="/leads"
              className="text-xs font-medium text-brand-600 hover:underline"
            >
              View leads
            </Link>
          </div>

          {summary.recent_activities.length === 0 ? (
            <p className="px-5 py-12 text-center text-sm text-slate-500">
              No lead activities recorded yet.
            </p>
          ) : (
            <ul className="divide-y divide-slate-100">
              {summary.recent_activities.map((item) => {
                const meta = ACTIVITY_TYPE_META[item.activity_type] || {
                  label: item.activity_type,
                  tone: 'neutral',
                };
                return (
                  <li
                    key={item.id}
                    className="flex flex-wrap items-start justify-between gap-2 px-5 py-3 hover:bg-slate-50/70"
                  >
                    <div className="min-w-0 space-y-0.5">
                      <div className="flex items-center gap-2">
                        <Link
                          to={`/leads/${item.lead_id}`}
                          className="text-sm font-medium text-slate-900 hover:text-brand-600"
                        >
                          {item.lead_name}
                        </Link>
                        <Badge tone={meta.tone}>{meta.label}</Badge>
                      </div>
                      <p className="text-xs text-slate-600">
                        {item.description}
                      </p>
                    </div>
                    <div className="text-right text-[11px] text-slate-400">
                      <p>{item.performed_by_name || 'System'}</p>
                      <p>{new Date(item.created_at).toLocaleString()}</p>
                    </div>
                  </li>
                );
              })}
            </ul>
          )}
        </Card>
      </section>
    </div>
  );
}
