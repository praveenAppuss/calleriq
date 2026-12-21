import {
  Bell,
  ChevronDown,
  ChevronRight,
  LogOut,
  Menu,
  Search,
} from 'lucide-react';
import { useState } from 'react';
import { useDispatch, useSelector } from 'react-redux';
import { useLocation, useNavigate } from 'react-router-dom';
import { NAV_ITEMS } from '../../config/navigation';
import { logoutUser } from '../../store/authSlice';
import { resetCallsState } from '../../store/callsSlice';
import { setGlobalSearchQuery, setMobileMenuOpen } from '../../store/uiSlice';

function getInitials(name, email) {
  if (name) {
    const parts = name.trim().split(/\s+/);
    if (parts.length >= 2) return `${parts[0][0]}${parts[1][0]}`.toUpperCase();
    return parts[0].slice(0, 2).toUpperCase();
  }
  return (email || 'CQ').slice(0, 2).toUpperCase();
}

export function Topbar() {
  const dispatch = useDispatch();
  const navigate = useNavigate();
  const location = useLocation();
  const searchQuery = useSelector((state) => state.ui.globalSearchQuery);
  const user = useSelector((state) => state.auth.user);
  const wsStatus = useSelector((state) => state.calls.wsStatus);
  const [menuOpen, setMenuOpen] = useState(false);

  const currentNav =
    NAV_ITEMS.find((item) => item.path === location.pathname) || NAV_ITEMS[0];

  const displayName = user?.full_name || user?.email || 'Authenticated User';
  const roleLabel = user?.role ? user.role.replace('_', ' ') : 'Member';
  const initials = getInitials(user?.full_name, user?.email);

  async function handleLogout() {
    setMenuOpen(false);
    dispatch(resetCallsState());
    await dispatch(logoutUser());
    navigate('/login', { replace: true });
  }

  return (
    <header className="sticky top-0 z-20 flex h-16 shrink-0 items-center justify-between gap-4 border-b border-surface-border bg-white px-4 sm:px-6">
      <div className="flex min-w-0 items-center gap-3">
        <button
          type="button"
          onClick={() => dispatch(setMobileMenuOpen(true))}
          className="rounded-lg border border-slate-200 p-2 text-slate-600 hover:bg-slate-50 lg:hidden"
          aria-label="Open navigation menu"
        >
          <Menu className="h-4 w-4" />
        </button>

        <nav
          aria-label="Breadcrumb"
          className="flex min-w-0 items-center gap-1.5 text-sm"
        >
          <span className="hidden text-slate-400 sm:inline">CallerIQ</span>
          <ChevronRight className="hidden h-3.5 w-3.5 text-slate-300 sm:inline" />
          <span className="truncate font-medium text-slate-800">
            {currentNav.label}
          </span>
        </nav>
      </div>

      <div className="flex items-center gap-2 sm:gap-3">
        <span
          title={`Screen-pop WebSocket status: ${wsStatus}`}
          className={`hidden items-center gap-1.5 rounded-full border px-2.5 py-1 text-[11px] font-medium sm:inline-flex ${
            wsStatus === 'connected'
              ? 'border-emerald-200 bg-emerald-50 text-emerald-700'
              : wsStatus === 'reconnecting' || wsStatus === 'connecting'
                ? 'border-amber-200 bg-amber-50 text-amber-700'
                : 'border-slate-200 bg-slate-50 text-slate-500'
          }`}
        >
          <span
            className={`h-1.5 w-1.5 rounded-full ${
              wsStatus === 'connected'
                ? 'bg-emerald-500'
                : wsStatus === 'reconnecting' || wsStatus === 'connecting'
                  ? 'bg-amber-500'
                  : 'bg-slate-400'
            }`}
          />
          {wsStatus === 'connected'
            ? 'Live'
            : wsStatus === 'reconnecting'
              ? 'Reconnecting'
              : wsStatus === 'connecting'
                ? 'Connecting'
                : 'Offline'}
        </span>

        <div className="relative hidden md:block">
          <Search className="pointer-events-none absolute left-3 top-1/2 h-4 w-4 -translate-y-1/2 text-slate-400" />
          <input
            type="search"
            value={searchQuery}
            onChange={(e) => dispatch(setGlobalSearchQuery(e.target.value))}
            placeholder="Search leads, numbers, reps..."
            aria-label="Global search"
            className="h-9 w-64 rounded-lg border border-slate-200 bg-slate-50 pl-9 pr-3 text-sm text-slate-700 placeholder:text-slate-400 transition-colors focus:border-brand-500 focus:bg-white focus:outline-none focus:ring-2 focus:ring-brand-500/15 lg:w-72"
          />
        </div>

        <button
          type="button"
          className="relative flex h-9 w-9 items-center justify-center rounded-lg border border-slate-200 text-slate-600 transition-colors hover:bg-slate-50 focus:outline-none focus:ring-2 focus:ring-brand-500/20"
          aria-label="Notifications"
          title="Notifications (Stage 04+)"
        >
          <Bell className="h-4 w-4" strokeWidth={1.8} />
        </button>

        <div className="relative">
          <button
            type="button"
            onClick={() => setMenuOpen((prev) => !prev)}
            className="flex items-center gap-2 rounded-lg border border-slate-200 py-1 pl-1.5 pr-2.5 text-left transition-colors hover:bg-slate-50 focus:outline-none focus:ring-2 focus:ring-brand-500/20"
            aria-expanded={menuOpen}
            aria-haspopup="menu"
          >
            <div className="flex h-7 w-7 items-center justify-center rounded-md bg-navy-900 text-xs font-semibold text-white">
              {initials}
            </div>
            <div className="hidden leading-tight sm:block">
              <p className="text-xs font-semibold text-slate-800">{displayName}</p>
              <p className="text-[11px] uppercase tracking-wide text-slate-500">
                {roleLabel}
              </p>
            </div>
            <ChevronDown className="h-3.5 w-3.5 text-slate-400" />
          </button>

          {menuOpen && (
            <div
              role="menu"
              className="absolute right-0 mt-2 w-56 rounded-lg border border-surface-border bg-white p-1.5 shadow-elevated"
            >
              <div className="border-b border-slate-100 px-2.5 py-2">
                <p className="truncate text-xs font-semibold text-slate-800">
                  {displayName}
                </p>
                <p className="truncate text-[11px] text-slate-500">
                  {user?.email}
                </p>
              </div>
              <button
                type="button"
                role="menuitem"
                onClick={handleLogout}
                className="mt-1 flex w-full items-center gap-2 rounded-md px-2.5 py-1.5 text-left text-xs font-medium text-rose-600 hover:bg-rose-50"
              >
                <LogOut className="h-3.5 w-3.5" />
                <span>Sign out</span>
              </button>
            </div>
          )}
        </div>
      </div>
    </header>
  );
}
