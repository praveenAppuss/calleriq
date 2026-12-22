import { render, screen, waitFor } from '@testing-library/react';
import { describe, expect, it, vi } from 'vitest';
import { SettingsPage } from '../pages/SettingsPage';
import { apiClient } from '../services/api';

vi.mock('../services/api', () => ({
  apiClient: {
    get: vi.fn(),
    patch: vi.fn(),
  },
}));

describe('SettingsPage (Telephony Integration)', () => {
  it('renders mock active status and missing credential warnings without secrets', async () => {
    apiClient.get.mockResolvedValueOnce({
      data: {
        integrations: [
          {
            provider: 'MOCK',
            display_name: 'Mock Simulator',
            mode: 'MOCK',
            is_enabled: true,
            is_implemented: true,
            webhook_url_path: '/api/v1/webhooks/mock/incoming/',
            required_env_vars: [],
            missing_env_vars: [],
            credentials_configured: true,
            status_label: 'MOCK_ACTIVE',
            notes: 'Active simulator.',
          },
          {
            provider: 'TWILIO',
            display_name: 'Twilio',
            mode: 'CLOUD_TELEPHONY',
            is_enabled: false,
            is_implemented: false,
            webhook_url_path: '/api/v1/webhooks/twilio',
            required_env_vars: ['TWILIO_ACCOUNT_SID', 'TWILIO_AUTH_TOKEN'],
            missing_env_vars: ['TWILIO_ACCOUNT_SID', 'TWILIO_AUTH_TOKEN'],
            credentials_configured: false,
            status_label: 'NOT_IMPLEMENTED',
            notes: 'Placeholder only.',
          },
        ],
      },
    });

    render(<SettingsPage />);
    await waitFor(() => {
      expect(screen.getByText('Mock Simulator')).toBeInTheDocument();
    });
    expect(screen.getByText('Mock Active')).toBeInTheDocument();
    expect(screen.getByText('Not Implemented')).toBeInTheDocument();
    expect(screen.getByText(/TWILIO_ACCOUNT_SID/)).toBeInTheDocument();
    expect(screen.getByRole('button', { name: /unavailable/i })).toBeDisabled();
  });
});
