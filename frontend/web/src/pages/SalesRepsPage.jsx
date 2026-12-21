import { UserCheck } from 'lucide-react';
import { ModulePlaceholder } from '../components/ui/ModulePlaceholder';

export function SalesRepsPage() {
  return (
    <ModulePlaceholder
      title="Sales Representatives"
      icon={UserCheck}
      description="Manage representative profiles, availability routing, and team structure."
      plannedCapabilities={[
        'JWT-authenticated representative accounts',
        'Role-based access control boundaries',
        'Caller routing availability status',
        'Individual call volume summaries',
      ]}
    />
  );
}
