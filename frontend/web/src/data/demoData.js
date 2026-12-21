/**
 * Explicitly marked static demo records used ONLY in Stage 01 UI preview.
 * Replaced by Django REST API queries in subsequent stages.
 */

export const DEMO_KPI_ITEMS = [
  {
    id: 'active-leads',
    label: 'Active Leads',
    value: '1,284',
    caption: 'Awaiting live backend API',
    badgeText: 'Demo',
  },
  {
    id: 'calls-today',
    label: 'Calls Logged',
    value: '86',
    caption: 'Sample daily volume',
    badgeText: 'Demo',
  },
  {
    id: 'avg-handle',
    label: 'Avg. Call Duration',
    value: '4m 18s',
    caption: 'Placeholder metric',
    badgeText: 'Demo',
  },
  {
    id: 'match-rate',
    label: 'Caller ID Match Rate',
    value: '91.4%',
    caption: 'Screen-pop lookup preview',
    badgeText: 'Demo',
  },
];

export const DEMO_CALL_VOLUME = [
  { day: 'Mon', inbound: 42, outbound: 28 },
  { day: 'Tue', inbound: 55, outbound: 34 },
  { day: 'Wed', inbound: 48, outbound: 39 },
  { day: 'Thu', inbound: 63, outbound: 41 },
  { day: 'Fri', inbound: 58, outbound: 36 },
  { day: 'Sat', inbound: 21, outbound: 12 },
  { day: 'Sun', inbound: 14, outbound: 8 },
];

export const DEMO_RECENT_ACTIVITIES = [
  {
    id: 'act-1',
    contact: 'Ananya Nair',
    company: 'Northstar Logistics',
    channel: 'Inbound Call',
    rep: 'Rahul Menon',
    outcome: 'Answered',
    tone: 'success',
    timestamp: 'Sample • 10:42 AM',
  },
  {
    id: 'act-2',
    contact: 'David Alvarez',
    company: 'Redwood Systems',
    channel: 'Outbound Call',
    rep: 'Priya Sharma',
    outcome: 'Completed',
    tone: 'info',
    timestamp: 'Sample • 10:18 AM',
  },
  {
    id: 'act-3',
    contact: 'Meera Krishnan',
    company: 'Helios Retail',
    channel: 'Inbound Call',
    rep: 'Arjun Patel',
    outcome: 'Missed',
    tone: 'warning',
    timestamp: 'Sample • 09:55 AM',
  },
  {
    id: 'act-4',
    contact: 'Unknown Caller',
    company: '+1 (415) 555-0192',
    channel: 'Inbound Call',
    rep: 'Unassigned',
    outcome: 'Failed',
    tone: 'danger',
    timestamp: 'Sample • 09:31 AM',
  },
  {
    id: 'act-5',
    contact: 'Hannah Brooks',
    company: 'Crestline Bio',
    channel: 'Outbound Call',
    rep: 'Priya Sharma',
    outcome: 'Answered',
    tone: 'success',
    timestamp: 'Sample • 09:10 AM',
  },
];
