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
  it('focuses on rep operations without simulator controls', () => {
    renderConsole();
    expect(screen.getByText(/no active call/i)).toBeInTheDocument();
    expect(screen.getByRole('button', { name: /rejected/i })).toBeInTheDocument();
    expect(
      screen.queryByRole('button', { name: /simulate incoming/i })
    ).not.toBeInTheDocument();
    expect(
      screen.queryByRole('button', { name: /^call$/i })
    ).not.toBeInTheDocument();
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
    expect(screen.getByText('NEW')).toBeInTheDocument();
    expect(screen.getByRole('button', { name: /^accept$/i })).toBeInTheDocument();
    expect(screen.getByRole('button', { name: /^reject$/i })).toBeInTheDocument();
    expect(screen.getByRole('button', { name: /create lead/i })).toBeInTheDocument();
  });

  it('shows Hang Up button and full customer context when call is connected', () => {
    renderConsole({
      activeScreenPop: {
        caller_type: 'KNOWN_LEAD',
        matched: true,
        can_view_lead: true,
        lead_id: 'lead-1',
        caller_name: 'Existing Lead',
        phone_number: '+919876500101',
        location: 'Kochi, IN',
        pipeline_name: 'Webinar Signups',
        pipeline_source: 'WEBINAR',
        notes: 'Enquired about batch timings.',
        incoming_call_count: 3,
        outgoing_call_count: 2,
        previous_incoming_handlers: ['Rahul One'],
        previous_outgoing_handlers: ['Priya Two'],
        recent_activities: [
          {
            id: 'act-1',
            activity_type: 'PIPELINE_UPDATE',
            description: 'Attended live webinar.',
            performed_by_name: 'Rahul One',
            created_at: '2026-12-20T10:00:00Z',
          },
        ],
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
    expect(screen.getByText('Enquired about batch timings.')).toBeInTheDocument();
    expect(screen.getByText('3')).toBeInTheDocument();
    expect(screen.getByText('2')).toBeInTheDocument();
    expect(screen.getByText(/Previous inbound handlers: Rahul One/)).toBeInTheDocument();
    expect(screen.getByText(/Attended live webinar\./)).toBeInTheDocument();
  });
});
