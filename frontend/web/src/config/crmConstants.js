export const LEAD_STATUS_OPTIONS = [
  { value: 'NEW', label: 'New', tone: 'info' },
  { value: 'CONTACTED', label: 'Contacted', tone: 'neutral' },
  { value: 'QUALIFIED', label: 'Qualified', tone: 'warning' },
  { value: 'CONVERTED', label: 'Converted', tone: 'success' },
  { value: 'LOST', label: 'Lost', tone: 'danger' },
];

export const PIPELINE_SOURCE_OPTIONS = [
  { value: 'WEBINAR', label: 'Webinar' },
  { value: 'SEMINAR', label: 'Seminar' },
  { value: 'META_ADS', label: 'Meta Ads' },
  { value: 'COLLEGE_DATA', label: 'College Data' },
  { value: 'REFERRAL', label: 'Referral' },
  { value: 'WEBSITE', label: 'Website' },
  { value: 'OTHER', label: 'Other' },
];

export const ACTIVITY_TYPE_META = {
  NOTE: { label: 'Note', tone: 'neutral' },
  STATUS_CHANGE: { label: 'Status Change', tone: 'warning' },
  PIPELINE_UPDATE: { label: 'Pipeline Update', tone: 'info' },
  ASSIGNMENT: { label: 'Assignment', tone: 'info' },
  CALL: { label: 'Call', tone: 'success' },
  OTHER: { label: 'Other', tone: 'neutral' },
};

export function getLeadStatusMeta(status) {
  return (
    LEAD_STATUS_OPTIONS.find((item) => item.value === status) || {
      value: status,
      label: status,
      tone: 'neutral',
    }
  );
}
