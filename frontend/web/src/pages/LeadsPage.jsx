import { Users } from 'lucide-react';
import { ModulePlaceholder } from '../components/ui/ModulePlaceholder';

export function LeadsPage() {
  return (
    <ModulePlaceholder
      title="Leads"
      icon={Users}
      description="Centralized lead directory, phone lookup index, and ownership assignment."
      plannedCapabilities={[
        'E.164 phone number normalization & deduplication',
        'Fast caller ID lookup for incoming screen-pops',
        'Lead creation, filtering, and lifecycle stages',
        'CSV import and bulk assignment workflows',
      ]}
    />
  );
}
