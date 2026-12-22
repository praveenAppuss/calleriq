import { configureStore } from '@reduxjs/toolkit';
import { render, screen } from '@testing-library/react';
import { Provider } from 'react-redux';
import { MemoryRouter } from 'react-router-dom';
import { describe, expect, it, vi } from 'vitest';
import { CallConsolePage } from '../pages/CallConsolePage';
import authReducer from '../store/authSlice';
import callsReducer from '../store/callsSlice';

vi.mock('../services/api', () => ({
  apiClient: {
    get: vi.fn(() => Promise.resolve({ data: { results: [], count: 0 } })),
  },
  gatewayClient: {
    post: vi.fn(() => Promise.resolve({ data: { django: { call_log_id: 'c1' } } })),
  },
}));

function renderConsole(callsOverrides = {}) {
  const store = configureStore({
    reducer: { auth: authReducer, calls: callsReducer },
    preloadedState: {
      auth: {
        user: { id: 'u1', email: 'demo.rep1@example.com', role: 'SALES_REP' },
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
        ...callsOverrides,
      },
    },
  });
  return render(
    <Provider store={store}>
      <MemoryRouter>
        <CallConsolePage />
      </MemoryRouter>
    </Provider>
  );
}

describe('CallConsolePage', () => {
  it('renders mock calling mode badge, presets, and history tabs', () => {
    renderConsole();
    expect(screen.getByText('Mock Calling Mode')).toBeInTheDocument();
    expect(screen.getByRole('button', { name: /^call$/i })).toBeInTheDocument();
    expect(screen.getByRole('button', { name: /simulate incoming/i })).toBeInTheDocument();
    expect(screen.getByRole('button', { name: /rejected/i })).toBeInTheDocument();
    expect(screen.getByText(/no active call/i)).toBeInTheDocument();
  });

  it('shows Accept and Reject controls for ringing incoming unknown caller', () => {
    renderConsole({
      activeScreenPop: {
        caller_type: 'NEW_CALLER',
        matched: false,
        can_view_lead: false,
        lead_id: null,
        caller_name: 'Unknown Caller',
        phone_number: '+14155559988',
        call: {
          id: 'c1',
          provider: 'mock',
          provider_call_id: 'sim-1',
          direction: 'INBOUND',
          status: 'RINGING',
        },
      },
    });
    expect(screen.getByText('NEW CALLER')).toBeInTheDocument();
    expect(screen.getByRole('button', { name: /^accept$/i })).toBeInTheDocument();
    expect(screen.getByRole('button', { name: /^reject$/i })).toBeInTheDocument();
  });

  it('shows Hang Up button when call is connected', () => {
    renderConsole({
      activeScreenPop: {
        caller_type: 'KNOWN_LEAD',
        matched: true,
        can_view_lead: true,
        lead_id: 'lead-1',
        caller_name: 'Demo Lead 01',
        phone_number: '+919876500101',
        call: {
          id: 'c1',
          provider: 'mock',
          provider_call_id: 'sim-2',
          direction: 'OUTBOUND',
          status: 'ANSWERED',
        },
      },
    });
    expect(screen.getByRole('button', { name: /hang up/i })).toBeInTheDocument();
    expect(screen.getByRole('link', { name: /open lead profile/i })).toBeInTheDocument();
  });
});
