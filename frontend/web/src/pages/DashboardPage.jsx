import { Activity, Clock, PhoneCall, PhoneIncoming, Users } from 'lucide-react';
import { Badge } from '../components/ui/Badge';
import { Card } from '../components/ui/Card';
import { KpiCard } from '../components/ui/KpiCard';
import {
  DEMO_CALL_VOLUME,
  DEMO_KPI_ITEMS,
  DEMO_RECENT_ACTIVITIES,
} from '../data/demoData';

const KPI_ICONS = {
  'active-leads': Users,
  'calls-today': PhoneCall,
  'avg-handle': Clock,
  'match-rate': PhoneIncoming,
};

const MAX_BAR_VALUE = Math.max(
  ...DEMO_CALL_VOLUME.map((row) => Math.max(row.inbound, row.outbound))
);

export function DashboardPage() {
  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-start justify-between gap-4">
        <div>
          <h1 className="text-xl font-semibold tracking-tight text-slate-900">
            Dashboard
          </h1>
          <p className="mt-1 text-sm text-slate-600">
            Overview of caller identification, CRM activity, and team readiness.
          </p>
        </div>
        <Badge tone="warning">Stage 01 • Static Demo Data</Badge>
      </div>

      <section
        aria-label="Key metrics"
        className="grid gap-4 sm:grid-cols-2 xl:grid-cols-4"
      >
        {DEMO_KPI_ITEMS.map((item) => (
          <KpiCard
            key={item.id}
            label={item.label}
            value={item.value}
            caption={item.caption}
            badgeText={item.badgeText}
            icon={KPI_ICONS[item.id]}
          />
        ))}
      </section>

      <section className="grid gap-6 lg:grid-cols-5">
        <Card className="p-5 lg:col-span-2">
          <div className="flex items-start justify-between gap-3">
            <div>
              <h2 className="text-sm font-semibold text-slate-900">
                Call Activity Preview
              </h2>
              <p className="mt-0.5 text-xs text-slate-500">
                Sample weekly inbound vs. outbound distribution
              </p>
            </div>
            <Badge tone="neutral">Demo Chart</Badge>
          </div>

          <div className="mt-6 flex h-48 items-end justify-between gap-2.5 px-1">
            {DEMO_CALL_VOLUME.map((entry) => {
              const inboundHeight = Math.round(
                (entry.inbound / MAX_BAR_VALUE) * 100
              );
              const outboundHeight = Math.round(
                (entry.outbound / MAX_BAR_VALUE) * 100
              );
              return (
                <div
                  key={entry.day}
                  className="flex flex-1 flex-col items-center gap-2"
                >
                  <div className="flex h-36 w-full items-end justify-center gap-1">
                    <div
                      className="w-2.5 rounded-t bg-brand-600 transition-opacity hover:opacity-85"
                      style={{ height: `${inboundHeight}%` }}
                      title={`${entry.day} inbound (demo): ${entry.inbound}`}
                    />
                    <div
                      className="w-2.5 rounded-t bg-slate-300 transition-opacity hover:opacity-85"
                      style={{ height: `${outboundHeight}%` }}
                      title={`${entry.day} outbound (demo): ${entry.outbound}`}
                    />
                  </div>
                  <span className="text-[11px] font-medium text-slate-500">
                    {entry.day}
                  </span>
                </div>
              );
            })}
          </div>

          <div className="mt-4 flex items-center gap-4 border-t border-slate-100 pt-3 text-xs text-slate-600">
            <span className="inline-flex items-center gap-1.5">
              <span className="h-2.5 w-2.5 rounded-sm bg-brand-600" />
              Inbound
            </span>
            <span className="inline-flex items-center gap-1.5">
              <span className="h-2.5 w-2.5 rounded-sm bg-slate-300" />
              Outbound
            </span>
          </div>
        </Card>

        <Card className="overflow-hidden lg:col-span-3">
          <div className="flex items-start justify-between gap-3 border-b border-slate-100 px-5 py-4">
            <div className="flex items-center gap-2.5">
              <Activity className="h-4 w-4 text-slate-500" />
              <div>
                <h2 className="text-sm font-semibold text-slate-900">
                  Recent Activity
                </h2>
                <p className="text-xs text-slate-500">
                  Illustrative records — not connected to live telephony
                </p>
              </div>
            </div>
            <Badge tone="neutral">Demo Data</Badge>
          </div>

          <div className="overflow-x-auto">
            <table className="w-full min-w-[540px] text-left text-sm">
              <thead>
                <tr className="border-b border-slate-100 bg-slate-50/70 text-[11px] font-semibold uppercase tracking-wider text-slate-500">
                  <th className="px-5 py-3">Contact</th>
                  <th className="px-4 py-3">Channel</th>
                  <th className="px-4 py-3">Rep</th>
                  <th className="px-4 py-3">Outcome</th>
                  <th className="px-5 py-3 text-right">Time</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-100">
                {DEMO_RECENT_ACTIVITIES.map((row) => (
                  <tr
                    key={row.id}
                    className="transition-colors hover:bg-slate-50/80"
                  >
                    <td className="px-5 py-3">
                      <p className="font-medium text-slate-900">{row.contact}</p>
                      <p className="text-xs text-slate-500">{row.company}</p>
                    </td>
                    <td className="px-4 py-3 text-xs text-slate-600">
                      {row.channel}
                    </td>
                    <td className="px-4 py-3 text-xs text-slate-600">
                      {row.rep}
                    </td>
                    <td className="px-4 py-3">
                      <Badge tone={row.tone}>{row.outcome}</Badge>
                    </td>
                    <td className="px-5 py-3 text-right text-xs text-slate-500">
                      {row.timestamp}
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </Card>
      </section>
    </div>
  );
}
