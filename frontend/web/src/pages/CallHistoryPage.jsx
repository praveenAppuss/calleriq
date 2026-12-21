import { PhoneCall } from 'lucide-react';
import { ModulePlaceholder } from '../components/ui/ModulePlaceholder';

export function CallHistoryPage() {
  return (
    <ModulePlaceholder
      title="Call History"
      icon={PhoneCall}
      description="Audit log of inbound, outbound, answered, completed, and failed call events."
      plannedCapabilities={[
        'Real-time call status ingestion from Call Gateway',
        'Duration, disposition, and follow-up notes',
        'Link calls directly to matched lead profiles',
        'Filter by rep, direction, and date range',
      ]}
    />
  );
}
