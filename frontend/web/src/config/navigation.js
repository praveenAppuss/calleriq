import {
  Headphones,
  Kanban,
  LayoutDashboard,
  PhoneCall,
  Radio,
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
    roles: ['ADMIN', 'MANAGER', 'SALES_REP'],
  },
  {
    label: 'Call Console',
    path: '/console',
    icon: Headphones,
    section: 'Workspace',
    roles: ['ADMIN', 'MANAGER', 'SALES_REP'],
  },
  {
    label: 'Leads',
    path: '/leads',
    icon: Users,
    section: 'CRM',
    roles: ['ADMIN', 'MANAGER', 'SALES_REP'],
  },
  {
    label: 'Call History',
    path: '/calls',
    icon: PhoneCall,
    section: 'CRM',
    roles: ['ADMIN', 'MANAGER', 'SALES_REP'],
  },
  {
    label: 'Pipelines',
    path: '/pipelines',
    icon: Kanban,
    section: 'CRM',
    roles: ['ADMIN', 'MANAGER', 'SALES_REP'],
  },
  {
    label: 'Call Simulator',
    path: '/simulator',
    icon: Radio,
    section: 'System',
    roles: ['ADMIN', 'MANAGER'],
  },
  {
    label: 'Sales Reps',
    path: '/sales-reps',
    icon: UserCheck,
    section: 'Team',
    roles: ['ADMIN', 'MANAGER'],
  },
  {
    label: 'Settings',
    path: '/settings',
    icon: Settings,
    section: 'System',
    roles: ['ADMIN'],
  },
];
