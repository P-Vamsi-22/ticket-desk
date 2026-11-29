interface StatCardProps {
  label: string;
  value: number;
  hint: string;
  tone?: 'neutral' | 'danger' | 'warning';
  /** When set, the whole card is a link (e.g. Overdue → #/tickets?overdue=1). */
  href?: string;
  linkLabel?: string;
}

/** One dashboard number (spec 001 FR-008). Tone is extra; the label always says what it is. */
export default function StatCard({ label, value, hint, tone = 'neutral', href, linkLabel }: StatCardProps) {
  const body = (
    <>
      <span className="stat-label">{label}</span>
      <span className="stat-value">{value}</span>
      <span className="stat-hint">{hint}</span>
      {href && <span className="stat-link">{linkLabel ?? 'View'} →</span>}
    </>
  );
  const className = `stat-card tone-${tone}`;
  return href ? (
    <a className={`${className} is-link`} href={href} aria-label={`${label}: ${value}. ${linkLabel ?? 'View'}`}>
      {body}
    </a>
  ) : (
    <div className={className}>{body}</div>
  );
}
