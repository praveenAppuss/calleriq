import { useEffect } from 'react';
import { useDispatch } from 'react-redux';
import { BrowserRouter, Navigate, Route, Routes } from 'react-router-dom';
import { ProtectedRoute } from './components/auth/ProtectedRoute';
import { AppShell } from './components/layout/AppShell';
import { CallConsolePage } from './pages/CallConsolePage';
import { CallHistoryPage } from './pages/CallHistoryPage';
import { CallSimulatorPage } from './pages/CallSimulatorPage';
import { DashboardPage } from './pages/DashboardPage';
import { LeadDetailPage } from './pages/LeadDetailPage';
import { LeadImportPage } from './pages/LeadImportPage';
import { LeadsPage } from './pages/LeadsPage';
import { LoginPage } from './pages/LoginPage';
import { PipelinesPage } from './pages/PipelinesPage';
import { SalesRepsPage } from './pages/SalesRepsPage';
import { SettingsPage } from './pages/SettingsPage';
import { setUnauthorizedHandler } from './services/api';
import { bootstrapAuth, forceLogout } from './store/authSlice';

export default function App() {
  const dispatch = useDispatch();

  useEffect(() => {
    setUnauthorizedHandler(() => {
      dispatch(forceLogout());
    });
    dispatch(bootstrapAuth());
  }, [dispatch]);

  return (
    <BrowserRouter>
      <Routes>
        <Route path="/login" element={<LoginPage />} />
        <Route
          element={
            <ProtectedRoute>
              <AppShell />
            </ProtectedRoute>
          }
        >
          <Route path="/" element={<DashboardPage />} />
          <Route path="/console" element={<CallConsolePage />} />
          <Route
            path="/simulator"
            element={
              <ProtectedRoute allowedRoles={['ADMIN', 'MANAGER']}>
                <CallSimulatorPage />
              </ProtectedRoute>
            }
          />
          <Route path="/leads" element={<LeadsPage />} />
          <Route
            path="/leads/import"
            element={
              <ProtectedRoute allowedRoles={['ADMIN']}>
                <LeadImportPage />
              </ProtectedRoute>
            }
          />
          <Route path="/leads/:id" element={<LeadDetailPage />} />
          <Route path="/calls" element={<CallHistoryPage />} />
          <Route path="/pipelines" element={<PipelinesPage />} />
          <Route
            path="/sales-reps"
            element={
              <ProtectedRoute allowedRoles={['ADMIN', 'MANAGER']}>
                <SalesRepsPage />
              </ProtectedRoute>
            }
          />
          <Route
            path="/settings"
            element={
              <ProtectedRoute allowedRoles={['ADMIN']}>
                <SettingsPage />
              </ProtectedRoute>
            }
          />
          <Route path="*" element={<Navigate to="/" replace />} />
        </Route>
      </Routes>
    </BrowserRouter>
  );
}
