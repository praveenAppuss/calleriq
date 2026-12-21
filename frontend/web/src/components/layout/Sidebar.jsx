import { NavLink } from 'react-router-dom';
import { PanelLeftClose, PanelLeftOpen, X } from 'lucide-react';
import { useDispatch, useSelector } from 'react-redux';
import { BrandLogo } from '../ui/BrandLogo';
import { NAV_ITEMS } from '../../config/navigation';
import { setMobileMenuOpen, toggleSidebar } from '../../store/uiSlice';

export function Sidebar() {
  const dispatch = useDispatch();
  const collapsed = useSelector((state) => state.ui.sidebarCollapsed);
  const mobileOpen = useSelector((state) => state.ui.mobileMenuOpen);
  const userRole = useSelector((state) => state.auth.user?.role);

  const visibleItems = NAV_ITEMS.filter(
    (item) => !item.roles || !userRole || item.roles.includes(userRole)
  );

  const groupedSections = visibleItems.reduce((acc, item) => {
    if (!acc[item.section]) acc[item.section] = [];
    acc[item.section].push(item);
    return acc;
  }, {});

  const content = (
    <div className="flex h-full flex-col bg-navy-900 text-slate-300 border-r border-navy-700">
      <div className="flex h-16 items-center justify-between border-b border-navy-700 px-4">
        <BrandLogo collapsed={collapsed} />
        <button
          type="button"
          onClick={() => dispatch(setMobileMenuOpen(false))}
          className="rounded-md p-1.5 text-slate-400 hover:bg-navy-800 hover:text-white lg:hidden"
          aria-label="Close navigation menu"
        >
          <X className="h-4 w-4" />
        </button>
      </div>

      <nav className="flex-1 overflow-y-auto px-3 py-5 space-y-6" aria-label="Primary">
        {Object.entries(groupedSections).map(([section, items]) => (
          <div key={section}>
            {!collapsed && (
              <p className="mb-2 px-2.5 text-[11px] font-semibold uppercase tracking-wider text-slate-500">
                {section}
              </p>
            )}
            <ul className="space-y-1">
              {items.map((item) => {
                const Icon = item.icon;
                return (
                  <li key={item.path}>
                    <NavLink
                      to={item.path}
                      end={item.path === '/'}
                      onClick={() => dispatch(setMobileMenuOpen(false))}
                      title={collapsed ? item.label : undefined}
                      className={({ isActive }) =>
                        `flex items-center gap-3 rounded-lg px-2.5 py-2 text-sm font-medium transition-colors ${
                          isActive
                            ? 'bg-brand-600/15 text-white ring-1 ring-inset ring-brand-500/30'
                            : 'text-slate-400 hover:bg-navy-800 hover:text-slate-100'
                        } ${collapsed ? 'justify-center' : ''}`
                      }
                    >
                      <Icon className="h-4 w-4 shrink-0" strokeWidth={1.8} />
                      {!collapsed && <span className="truncate">{item.label}</span>}
                    </NavLink>
                  </li>
                );
              })}
            </ul>
          </div>
        ))}
      </nav>

      <div className="border-t border-navy-700 p-3">
        <button
          type="button"
          onClick={() => dispatch(toggleSidebar())}
          className="hidden w-full items-center justify-center gap-2 rounded-lg px-2.5 py-2 text-xs font-medium text-slate-400 transition-colors hover:bg-navy-800 hover:text-slate-200 lg:flex"
          aria-label={collapsed ? 'Expand sidebar' : 'Collapse sidebar'}
        >
          {collapsed ? (
            <PanelLeftOpen className="h-4 w-4" />
          ) : (
            <>
              <PanelLeftClose className="h-4 w-4" />
              <span>Collapse sidebar</span>
            </>
          )}
        </button>
      </div>
    </div>
  );

  return (
    <>
      <aside
        className={`hidden shrink-0 transition-[width] duration-200 lg:block ${
          collapsed ? 'w-[72px]' : 'w-60'
        }`}
      >
        {content}
      </aside>

      {mobileOpen && (
        <div className="fixed inset-0 z-40 flex lg:hidden">
          <button
            type="button"
            aria-label="Dismiss navigation backdrop"
            className="fixed inset-0 bg-slate-950/60"
            onClick={() => dispatch(setMobileMenuOpen(false))}
          />
          <aside className="relative z-50 w-64 max-w-[80vw]">{content}</aside>
        </div>
      )}
    </>
  );
}
