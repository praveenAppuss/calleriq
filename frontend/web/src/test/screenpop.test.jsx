import { configureStore } from '@reduxjs/toolkit';
import { render, screen } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { Provider } from 'react-redux';
import { MemoryRouter } from 'react-router-dom';
import { describe, expect, it } from 'vitest';
import { CallerScreenPop } from '../components/calls/CallerScreenPop';
import callsReducer from '../store/callsSlice';

function renderPop(screenPop) {
  const store = configureStore({
    reducer: { calls: callsReducer },
    preloadedState: {
      calls: {
        wsStatus: 'connected',
        activeScreenPop: screenPop,
        activeEventType: 'incoming_call',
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
        <CallerScreenPop />
      </MemoryRouter>
    </Provider>
  );
}

describe('CallerScreenPop', () => {
  it('renders authorized known lead with Open Lead link and dismisses cleanly', async () => {
    const user = userEvent.setup();
    renderPop({
      caller_type: 'KNOWN_LEAD',
      matched: true,
      can_view_lead: true,
      lead_id: 'lead-123',
      caller_name: 'Ananya Nair',
      phone_number: '+919876500101',
      location: 'Kochi, IN',
      pipeline_name: 'Webinar Signups',
      lead_status: 'QUALIFIED',
      assigned_rep_name: 'Rahul Menon',
      recent_call_summary: 'INBOUND COMPLETED (120s)',
      call: { provider: 'mock', direction: 'INBOUND', status: 'RINGING' },
    });

    expect(screen.getByText('Ananya Nair')).toBeInTheDocument();
    expect(screen.getByRole('link', { name: /open lead/i })).toHaveAttribute(
      'href',
      '/leads/lead-123'
    );

    await user.click(screen.getByRole('button', { name: /dismiss caller popup/i }));
    expect(screen.queryByText('Ananya Nair')).not.toBeInTheDocument();
  });

  it('hides Open Lead link for masked cross-representative screen-pop', () => {
    renderPop({
      caller_type: 'KNOWN_LEAD',
      matched: true,
      can_view_lead: false,
      lead_id: null,
      caller_name: 'David Alvarez',
      phone_number: '+141****202',
      location: 'San Francisco, US',
      pipeline_name: 'Meta Ads',
      lead_status: null,
      assigned_rep_name: 'Priya Sharma',
      recent_call_summary: null,
      call: { provider: 'mock', direction: 'INBOUND', status: 'RINGING' },
    });

    expect(screen.getByText('David Alvarez')).toBeInTheDocument();
    expect(screen.getByText('+141****202')).toBeInTheDocument();
    expect(screen.queryByRole('link', { name: /open lead/i })).not.toBeInTheDocument();
  });

  it('renders NEW badge for unknown callers', () => {
    renderPop({
      caller_type: 'NEW_CALLER',
      matched: false,
      can_view_lead: false,
      lead_id: null,
      caller_name: 'Unknown Caller',
      phone_number: '+14155559999',
      location: '',
      call: { provider: 'mock', direction: 'INBOUND', status: 'RINGING' },
    });

    expect(screen.getByText('Unknown Caller')).toBeInTheDocument();
    expect(screen.getByText('NEW')).toBeInTheDocument();
    expect(
      screen.getByText(/no matching crm lead found/i)
    ).toBeInTheDocument();
  });
});
