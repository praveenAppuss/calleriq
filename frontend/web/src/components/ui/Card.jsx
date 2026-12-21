export function Card({ children, className = '' }) {
  return (
    <div
      className={`rounded-xl border border-surface-border bg-surface-card shadow-card ${className}`}
    >
      {children}
    </div>
  );
}
