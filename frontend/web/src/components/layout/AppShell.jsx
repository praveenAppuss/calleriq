import { Outlet } from 'react-router-dom';
import { useCallWebSocket } from '../../hooks/useCallWebSocket';
import { CallerScreenPop } from '../calls/CallerScreenPop';
import { Sidebar } from './Sidebar';
import { Topbar } from './Topbar';

export function AppShell() {
  useCallWebSocket();

  return (
    <div className="flex h-screen overflow-hidden bg-surface-canvas">
      <Sidebar />
      <div className="flex min-w-0 flex-1 flex-col overflow-hidden">
        <Topbar />
        <main className="flex-1 overflow-y-auto px-4 py-6 sm:px-6 lg:px-8">
          <div className="mx-auto max-w-7xl">
            <Outlet />
          </div>
        </main>
      </div>
      <CallerScreenPop />
    </div>
  );
}
