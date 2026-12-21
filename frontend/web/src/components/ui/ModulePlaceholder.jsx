import { ArrowRight, Layers } from 'lucide-react';
import { Card } from './Card';
import { Badge } from './Badge';

export function ModulePlaceholder({
  title,
  stage = 'Planned — Stage 02+',
  description,
  icon: Icon = Layers,
  plannedCapabilities = [],
}) {
  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-start justify-between gap-4">
        <div>
          <h1 className="text-xl font-semibold tracking-tight text-slate-900">
            {title}
          </h1>
          <p className="mt-1 text-sm text-slate-600">{description}</p>
        </div>
        <Badge tone="info">{stage}</Badge>
      </div>

      <Card className="p-6">
        <div className="flex flex-col gap-5 sm:flex-row sm:items-start">
          <div className="flex h-11 w-11 shrink-0 items-center justify-center rounded-lg border border-slate-200 bg-slate-50 text-slate-700">
            <Icon className="h-5 w-5" strokeWidth={1.8} />
          </div>
          <div className="min-w-0 flex-1">
            <h2 className="text-sm font-semibold text-slate-900">
              Module shell ready for backend integration
            </h2>
            <p className="mt-1 text-sm leading-relaxed text-slate-600">
              This screen establishes the navigation structure and design system
              for {title.toLowerCase()}. Live API wiring and domain logic are
              intentionally deferred to keep Stage 01 focused on architecture.
            </p>

            {plannedCapabilities.length > 0 && (
              <ul className="mt-4 grid gap-2 sm:grid-cols-2">
                {plannedCapabilities.map((item) => (
                  <li
                    key={item}
                    className="flex items-center gap-2 rounded-lg border border-slate-100 bg-slate-50/70 px-3 py-2 text-xs font-medium text-slate-700"
                  >
                    <ArrowRight className="h-3.5 w-3.5 shrink-0 text-brand-600" />
                    <span>{item}</span>
                  </li>
                ))}
              </ul>
            )}
          </div>
        </div>
      </Card>
    </div>
  );
}
