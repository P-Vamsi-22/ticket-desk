interface StatCardProps {
  label: string;
  value: number | string;
  hint: string;
  tone?: 'neutral' | 'danger' | 'warning';
  /** When set, the figure is a link (e.g. Overdue → #/tickets?overdue=1). */
  href?: string;
  linkLabel?: string;
}

/** One dashboard count (spec 001 FR-008): a quiet figure, the label always says what it is. */
export default function StatCard({ label, value, hint, tone = 'neutral', href, linkLabel }: StatCardProps) {
  const body = (
    <>
      <span className="stat-value">{value}</span>
      <span className="stat-label">{label}</span>
      <span className="stat-hint">{href ? (linkLabel ?? hint) : hint}</span>
    </>
  );
  const className = `stat-card tone-${tone}${value === 0 ? ' is-zero' : ''}`;
  return href ? (
    <a className={`${className} is-link`} href={href} aria-label={`${label}: ${value}. ${linkLabel ?? 'View'}`}>
      {body}
    </a>
  ) : (
    <div className={className}>{body}</div>
  );
}
