import { Kanban } from 'lucide-react';
import { ModulePlaceholder } from '../components/ui/ModulePlaceholder';

export function PipelinesPage() {
  return (
    <ModulePlaceholder
      title="Pipelines"
      icon={Kanban}
      description="Visual sales pipeline stages connected to lead qualification and call outcomes."
      plannedCapabilities={[
        'Customizable stages owned by Django Core',
        'Deal value summaries per stage',
        'Stage transition audit history',
        'Automated follow-up reminders',
      ]}
    />
  );
}
