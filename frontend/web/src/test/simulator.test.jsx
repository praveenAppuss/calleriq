import { configureStore } from '@reduxjs/toolkit';
import { fireEvent, render, screen, waitFor } from '@testing-library/react';
import { Provider } from 'react-redux';
import { MemoryRouter } from 'react-router-dom';
import { beforeEach, describe, expect, it, vi } from 'vitest';
import { CallSimulatorPage } from '../pages/CallSimulatorPage';
import authReducer from '../store/authSlice';
import callsReducer from '../store/callsSlice';

const mockApiGet = vi.fn();
const mockGatewayPost = vi.fn();

vi.mock('../services/api', () => ({
  apiClient: {
    get: (...args) => mockApiGet(...args),
  },
  gatewayClient: {
    post: (...args) => mockGatewayPost(...args),
  },
}));

function renderSimulator() {
  const store = configureStore({
    reducer: { auth: authReducer, calls: callsReducer },
    preloadedState: {
      auth: {
        user: { id: 'u-admin', email: 'admin@example.com', role: 'ADMIN' },
        isAuthenticated: true,
        isBootstrapping: false,
      },
      calls: {
        wsStatus: 'connected',
        activeScreenPop: null,
        activeEventType: null,
        recentScreenPops: [],
        history: [],
        historyCount: 0,
        historyPage: 1,
        historyPageSize: 20,
        historyLoading: false,
        historyError: null,
      },
    },
  });
  return render(
    <Provider store={store}>
      <MemoryRouter>
        <CallSimulatorPage />
      </MemoryRouter>
    </Provider>
  );
}

describe('CallSimulatorPage', () => {
  beforeEach(() => {
    vi.clearAllMocks();
    mockApiGet.mockImplementation((url) => {
      if (url === '/pipelines/') {
        return Promise.resolve({
          data: {
            results: [
              { id: 'pipe-1', name: 'Webinar Intake', source_type: 'WEBINAR' },
            ],
          },
        });
      }
      if (url === '/calls/simulator/leads/') {
        return Promise.resolve({
          data: {
            pipelines: [
              { id: 'pipe-1', name: 'Webinar Intake', source_type: 'WEBINAR', is_demo: true },
            ],
            leads: [
              {
                id: 'lead-1',
                full_name: 'Priya Nair',
                phone_number: '+919876501111',
                pipeline_id: 'pipe-1',
                pipeline_name: 'Webinar Intake',
                pipeline_source: 'WEBINAR',
                status: 'NEW',
                assigned_rep_name: 'Rep One',
                location: 'Kochi',
                is_demo: true,
              },
            ],
          },
        });
      }
      if (url === '/calls/screen-pop/lookup/') {
        return Promise.resolve({
          data: {
            caller_type: 'KNOWN_LEAD',
            matched: true,
            caller_name: 'Priya Nair',
            phone_number: '+919876501111',
            pipeline_name: 'Webinar Intake',
            pipeline_source: 'WEBINAR',
          },
        });
      }
      return Promise.resolve({ data: { results: [], count: 0 } });
    });

    mockGatewayPost.mockResolvedValue({
      data: {
        django: {
          call_log_id: 'call-123',
          status: 'RINGING',
          routing_stage: 'PRIMARY',
          matched_lead_id: 'lead-1',
        },
      },
    });
  });

  it('loads real DB leads and does not send pipeline as source of truth', async () => {
    renderSimulator();

    expect(await screen.findByText('Priya Nair')).toBeInTheDocument();
    expect(screen.getByText('+919876501111')).toBeInTheDocument();

    fireEvent.click(
      screen.getByRole('button', { name: /simulate incoming call/i })
    );

    await waitFor(() => {
      expect(mockGatewayPost).toHaveBeenCalledTimes(1);
    });

    const [endpoint, payload] = mockGatewayPost.mock.calls[0];
    expect(endpoint).toBe('/webhooks/mock/incoming/');
    expect(payload.phone_number).toBe('+919876501111');
    expect(payload).not.toHaveProperty('pipeline');
    expect(payload).not.toHaveProperty('pipeline_id');
    expect(payload).not.toHaveProperty('pipeline_source');
  });

  it('supports unknown caller simulation showing NEW indicator', async () => {
    mockApiGet.mockImplementation((url) => {
      if (url === '/pipelines/') return Promise.resolve({ data: { results: [] } });
      if (url === '/calls/simulator/leads/') return Promise.resolve({ data: { leads: [] } });
      if (url === '/calls/screen-pop/lookup/') {
        return Promise.resolve({
          data: {
            caller_type: 'NEW_CALLER',
            matched: false,
            caller_name: 'Unknown Caller',
            phone_number: '+14155559999',
          },
        });
      }
      return Promise.resolve({ data: { results: [], count: 0 } });
    });
    mockGatewayPost.mockResolvedValue({
      data: {
        django: {
          call_log_id: 'call-unknown',
          status: 'RINGING',
          routing_stage: 'FALLBACK',
          matched_lead_id: null,
        },
      },
    });

    renderSimulator();
    fireEvent.click(screen.getByRole('button', { name: /unknown caller/i }));

    const input = screen.getByLabelText(/incoming phone number/i);
    fireEvent.change(input, { target: { value: '+14155559999' } });
    fireEvent.click(
      screen.getByRole('button', { name: /simulate incoming call/i })
    );

    expect(
      await screen.findByText(/NEW \(Unmatched Caller\)/i)
    ).toBeInTheDocument();
  });
});
