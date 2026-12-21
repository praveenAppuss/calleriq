import {
  Kanban,
  LayoutDashboard,
  PhoneCall,
  Settings,
  UserCheck,
  Users,
} from 'lucide-react';

export const NAV_ITEMS = [
  {
    label: 'Dashboard',
    path: '/',
    icon: LayoutDashboard,
    section: 'Workspace',
  },
  {
    label: 'Leads',
    path: '/leads',
    icon: Users,
    section: 'CRM',
  },
  {
    label: 'Call History',
    path: '/calls',
    icon: PhoneCall,
    section: 'CRM',
  },
  {
    label: 'Pipelines',
    path: '/pipelines',
    icon: Kanban,
    section: 'CRM',
  },
  {
    label: 'Sales Reps',
    path: '/sales-reps',
    icon: UserCheck,
    section: 'Team',
  },
  {
    label: 'Settings',
    path: '/settings',
    icon: Settings,
    section: 'System',
  },
];
