import { useState } from 'react';
import {
  ArrowLeftRight,
  Clock,
  Loader2,
  MessageSquare,
  PhoneCall,
  Plus,
  UserCheck,
} from 'lucide-react';
import { ACTIVITY_TYPE_META } from '../../config/crmConstants';
import { Badge } from '../ui/Badge';
import { Card } from '../ui/Card';

const ACTIVITY_ICONS = {
  NOTE: MessageSquare,
  STATUS_CHANGE: ArrowLeftRight,
  PIPELINE_UPDATE: ArrowLeftRight,
  ASSIGNMENT: UserCheck,
  CALL: PhoneCall,
  OTHER: Clock,
};

export function ActivityTimeline({
  activities = [],
  loading = false,
  onAddActivity,
}) {
  const [activityType, setActivityType] = useState('NOTE');
  const [description, setDescription] = useState('');
  const [submitting, setSubmitting] = useState(false);
  const [error, setError] = useState('');

  async function handleSubmit(event) {
    event.preventDefault();
    if (!description.trim()) {
      setError('Please enter a description for this activity.');
      return;
    }
    setError('');
    setSubmitting(true);
    const err = await onAddActivity({
      activity_type: activityType,
      description: description.trim(),
    });
    setSubmitting(false);
    if (err) {
      setError(err);
    } else {
      setDescription('');
    }
  }

  return (
    <Card className="p-5 space-y-5">
      <div>
        <h2 className="text-sm font-semibold text-slate-900">
          Activity Timeline
        </h2>
        <p className="text-xs text-slate-500">
          Chronological audit history of notes, status updates, and assignments.
        </p>
      </div>

      <form
        onSubmit={handleSubmit}
        className="space-y-3 rounded-lg border border-slate-100 bg-slate-50/70 p-3.5"
      >
        <div className="flex flex-wrap items-center gap-2">
          <select
            aria-label="Activity type"
            value={activityType}
            onChange={(e) => setActivityType(e.target.value)}
            className="h-8 rounded-lg border border-slate-200 bg-white px-2.5 text-xs font-medium text-slate-700 focus:border-brand-500 focus:outline-none"
          >
            <option value="NOTE">Note</option>
            <option value="CALL">Call Summary</option>
            <option value="OTHER">Other</option>
          </select>
          <input
            type="text"
            placeholder="Add a note or follow-up summary..."
            value={description}
            onChange={(e) => setDescription(e.target.value)}
            className="h-8 min-w-[200px] flex-1 rounded-lg border border-slate-200 bg-white px-3 text-sm focus:border-brand-500 focus:outline-none"
          />
          <button
            type="submit"
            disabled={submitting}
            className="inline-flex h-8 items-center gap-1.5 rounded-lg bg-brand-600 px-3 text-xs font-medium text-white hover:bg-brand-700 disabled:opacity-60"
          >
            {submitting ? (
              <Loader2 className="h-3.5 w-3.5 animate-spin" />
            ) : (
              <Plus className="h-3.5 w-3.5" />
            )}
            <span>Add</span>
          </button>
        </div>
        {error && <p className="text-xs text-rose-600">{error}</p>}
      </form>

      {loading ? (
        <div className="flex items-center gap-2 py-6 text-sm text-slate-500">
          <Loader2 className="h-4 w-4 animate-spin" />
          <span>Loading activities...</span>
        </div>
      ) : activities.length === 0 ? (
        <p className="py-6 text-center text-sm text-slate-500">
          No activities recorded for this lead yet.
        </p>
      ) : (
        <ol className="space-y-4">
          {activities.map((item) => {
            const meta = ACTIVITY_TYPE_META[item.activity_type] || {
              label: item.activity_type,
              tone: 'neutral',
            };
            const Icon = ACTIVITY_ICONS[item.activity_type] || Clock;
            return (
              <li
                key={item.id}
                className="flex items-start gap-3 border-l-2 border-slate-200 pl-4"
              >
                <div className="mt-0.5 flex h-7 w-7 shrink-0 items-center justify-center rounded-md border border-slate-200 bg-white text-slate-600">
                  <Icon className="h-3.5 w-3.5" />
                </div>
                <div className="min-w-0 flex-1 space-y-1">
                  <div className="flex flex-wrap items-center gap-2">
                    <Badge tone={meta.tone}>{meta.label}</Badge>
                    <span className="text-xs text-slate-500">
                      {item.performed_by?.full_name || 'System'}
                    </span>
                    <span className="text-xs text-slate-400">
                      {new Date(item.created_at).toLocaleString()}
                    </span>
                  </div>
                  <p className="text-sm text-slate-700">{item.description}</p>
                </div>
              </li>
            );
          })}
        </ol>
      )}
    </Card>
  );
}
