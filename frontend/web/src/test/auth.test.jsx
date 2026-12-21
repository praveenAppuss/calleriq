import { configureStore } from '@reduxjs/toolkit';
import { render, screen } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { Provider } from 'react-redux';
import { MemoryRouter, Route, Routes } from 'react-router-dom';
import { describe, expect, it } from 'vitest';
import { ProtectedRoute } from '../components/auth/ProtectedRoute';
import { LoginPage } from '../pages/LoginPage';
import authReducer from '../store/authSlice';
import uiReducer from '../store/uiSlice';

function renderWithStore(ui, { preloadedState, route = '/' } = {}) {
  const store = configureStore({
    reducer: { auth: authReducer, ui: uiReducer },
    preloadedState,
  });
  return render(
    <Provider store={store}>
      <MemoryRouter initialEntries={[route]}>{ui}</MemoryRouter>
    </Provider>
  );
}

describe('CallerIQ Authentication UI', () => {
  it('validates empty and invalid email submission on LoginPage', async () => {
    const user = userEvent.setup();
    renderWithStore(<LoginPage />, {
      route: '/login',
      preloadedState: {
        auth: {
          user: null,
          isAuthenticated: false,
          isBootstrapping: false,
          isSubmitting: false,
          error: null,
        },
      },
    });

    await user.click(screen.getByRole('button', { name: /sign in/i }));
    expect(
      screen.getByText(/please enter a valid work email address/i)
    ).toBeInTheDocument();

    await user.type(screen.getByLabelText(/work email/i), 'rep@example.com');
    await user.click(screen.getByRole('button', { name: /sign in/i }));
    expect(screen.getByText(/please enter your password/i)).toBeInTheDocument();
  });

  it('redirects unauthenticated users away from protected routes', () => {
    renderWithStore(
      <Routes>
        <Route
          path="/"
          element={
            <ProtectedRoute>
              <div>Private Dashboard</div>
            </ProtectedRoute>
          }
        />
        <Route path="/login" element={<div>Login Screen</div>} />
      </Routes>,
      {
        route: '/',
        preloadedState: {
          auth: {
            user: null,
            isAuthenticated: false,
            isBootstrapping: false,
            isSubmitting: false,
            error: null,
          },
        },
      }
    );

    expect(screen.getByText('Login Screen')).toBeInTheDocument();
    expect(screen.queryByText('Private Dashboard')).not.toBeInTheDocument();
  });

  it('shows session verification loader while bootstrapping', () => {
    renderWithStore(
      <ProtectedRoute>
        <div>Private Dashboard</div>
      </ProtectedRoute>,
      {
        preloadedState: {
          auth: {
            user: null,
            isAuthenticated: false,
            isBootstrapping: true,
            isSubmitting: false,
            error: null,
          },
        },
      }
    );

    expect(screen.getByText(/verifying session/i)).toBeInTheDocument();
  });
});
