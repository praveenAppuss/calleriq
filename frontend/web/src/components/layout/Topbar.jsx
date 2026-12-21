import { Bell, ChevronDown, ChevronRight, Menu, Search } from 'lucide-react';
import { useState } from 'react';
import { useDispatch, useSelector } from 'react-redux';
import { useLocation } from 'react-router-dom';
import { NAV_ITEMS } from '../../config/navigation';
import { setGlobalSearchQuery, setMobileMenuOpen } from '../../store/uiSlice';

export function Topbar() {
  const dispatch = useDispatch();
  const location = useLocation();
  const searchQuery = useSelector((state) => state.ui.globalSearchQuery);
  const [menuOpen, setMenuOpen] = useState(false);

  const currentNav =
    NAV_ITEMS.find((item) => item.path === location.pathname) || NAV_ITEMS[0];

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
          title="Notifications (Stage 02+)"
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
              PM
            </div>
            <div className="hidden leading-tight sm:block">
              <p className="text-xs font-semibold text-slate-800">Workspace User</p>
              <p className="text-[11px] text-slate-500">Demo Shell</p>
            </div>
            <ChevronDown className="h-3.5 w-3.5 text-slate-400" />
          </button>

          {menuOpen && (
            <div
              role="menu"
              className="absolute right-0 mt-2 w-52 rounded-lg border border-surface-border bg-white p-1.5 shadow-elevated"
            >
              <div className="border-b border-slate-100 px-2.5 py-2">
                <p className="text-xs font-semibold text-slate-800">Stage 01 Shell</p>
                <p className="text-[11px] text-slate-500">
                  Authentication pending Stage 02
                </p>
              </div>
              <button
                type="button"
                role="menuitem"
                onClick={() => setMenuOpen(false)}
                className="mt-1 w-full rounded-md px-2.5 py-1.5 text-left text-xs font-medium text-slate-600 hover:bg-slate-50"
              >
                Close menu
              </button>
            </div>
          )}
        </div>
      </div>
    </header>
  );
}
