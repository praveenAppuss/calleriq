/**
 * CallerIQ brand wordmark and geometric signal mark.
 */
export function BrandLogo({ collapsed = false }) {
  return (
    <div className="flex items-center gap-2.5 select-none">
      <div className="flex h-8 w-8 shrink-0 items-center justify-center rounded-lg bg-brand-600 text-white shadow-sm">
        <svg
          width="18"
          height="18"
          viewBox="0 0 24 24"
          fill="none"
          aria-hidden="true"
        >
          <path
            d="M6.5 4.75h3l1.5 4-2 1.25a11.5 11.5 0 0 0 5 5l1.25-2 4 1.5v3a2 2 0 0 1-2.18 2A16.5 16.5 0 0 1 4.5 6.93 2 2 0 0 1 6.5 4.75Z"
            stroke="currentColor"
            strokeWidth="1.8"
            strokeLinecap="round"
            strokeLinejoin="round"
          />
          <path
            d="M15.5 5.5a3.5 3.5 0 0 1 3 3"
            stroke="currentColor"
            strokeWidth="1.8"
            strokeLinecap="round"
          />
          <path
            d="M15.5 2.5a6.5 6.5 0 0 1 6 6"
            stroke="currentColor"
            strokeWidth="1.8"
            strokeLinecap="round"
          />
        </svg>
      </div>
      {!collapsed && (
        <div className="leading-tight">
          <span className="text-[15px] font-semibold tracking-tight text-white">
            Caller<span className="text-brand-500">IQ</span>
          </span>
          <p className="text-[10px] font-medium uppercase tracking-wider text-slate-400">
            CRM Platform
          </p>
        </div>
      )}
    </div>
  );
}
