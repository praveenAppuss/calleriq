import { Settings } from 'lucide-react';
import { ModulePlaceholder } from '../components/ui/ModulePlaceholder';

export function SettingsPage() {
  return (
    <ModulePlaceholder
      title="Settings"
      icon={Settings}
      description="Workspace configuration, telephony adapter settings, and security controls."
      plannedCapabilities={[
        'Telephony provider webhook configuration',
        'Internal service token rotation guidance',
        'Notification & screen-pop preferences',
        'WebSocket connection diagnostics',
      ]}
    />
  );
}
