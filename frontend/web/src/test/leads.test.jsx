import { configureStore } from '@reduxjs/toolkit';
import { render, screen } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { Provider } from 'react-redux';
import { MemoryRouter } from 'react-router-dom';
import { describe, expect, it, vi } from 'vitest';
import { ActivityTimeline } from '../components/leads/ActivityTimeline';
import { LeadFormModal } from '../components/leads/LeadFormModal';
import { PipelinesPage } from '../pages/PipelinesPage';
import authReducer from '../store/authSlice';
import leadsReducer from '../store/leadsSlice';
import pipelinesReducer from '../store/pipelinesSlice';
import uiReducer from '../store/uiSlice';

vi.mock('../services/api', () => ({
  apiClient: {
    get: vi.fn(() => Promise.resolve({ data: { results: [] } })),
    post: vi.fn(() => Promise.resolve({ data: {} })),
    patch: vi.fn(() => Promise.resolve({ data: {} })),
    delete: vi.fn(() => Promise.resolve({ data: {} })),
  },
  gatewayClient: {},
  setUnauthorizedHandler: vi.fn(),
}));

function renderWithStore(ui, preloadedState) {
  const store = configureStore({
    reducer: {
      auth: authReducer,
      leads: leadsReducer,
      pipelines: pipelinesReducer,
      ui: uiReducer,
    },
    preloadedState,
  });
  return render(
    <Provider store={store}>
      <MemoryRouter>{ui}</MemoryRouter>
    </Provider>
  );
}

describe('Stage 04 CRM UI', () => {
  it('validates required fields in LeadFormModal', async () => {
    const user = userEvent.setup();
    const onSubmit = vi.fn();
    render(
      <LeadFormModal
        open={true}
        mode="create"
        pipelines={[{ id: 'p1', name: 'Webinar', is_active: true }]}
        onClose={vi.fn()}
        onSubmit={onSubmit}
      />
    );

    await user.click(screen.getByRole('button', { name: /create lead/i }));
    expect(screen.getByText(/full name is required/i)).toBeInTheDocument();

    await user.type(screen.getByLabelText(/full name/i), 'Jane Doe');
    await user.click(screen.getByRole('button', { name: /create lead/i }));
    expect(
      screen.getByText(/phone number with country code is required/i)
    ).toBeInTheDocument();
    expect(onSubmit).not.toHaveBeenCalled();
  });

  it('renders activity timeline entries and allows adding a note', async () => {
    const user = userEvent.setup();
    const onAddActivity = vi.fn(() => Promise.resolve(null));
    render(
      <ActivityTimeline
        activities={[
          {
            id: 'a1',
            activity_type: 'STATUS_CHANGE',
            description: 'Status changed from NEW to QUALIFIED.',
            performed_by: { full_name: 'Vikram Rao' },
            created_at: new Date().toISOString(),
          },
        ]}
        onAddActivity={onAddActivity}
      />
    );

    expect(
      screen.getByText(/status changed from new to qualified/i)
    ).toBeInTheDocument();
    await user.type(
      screen.getByPlaceholderText(/add a note/i),
      'Sent follow-up email.'
    );
    await user.click(screen.getByRole('button', { name: /^add$/i }));
    expect(onAddActivity).toHaveBeenCalledWith({
      activity_type: 'NOTE',
      description: 'Sent follow-up email.',
    });
  });

  it('shows New pipeline button only for ADMIN role', async () => {
    renderWithStore(<PipelinesPage />, {
      auth: {
        user: { id: 'u1', role: 'SALES_REP', email: 'rep@example.com' },
        isAuthenticated: true,
        isBootstrapping: false,
      },
      pipelines: { items: [], loading: false, error: null },
    });
    expect(
      screen.queryByRole('button', { name: /new pipeline/i })
    ).not.toBeInTheDocument();
  });
});
