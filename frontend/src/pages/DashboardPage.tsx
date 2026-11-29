import { useEffect, useState } from 'react';
import { errorMessage } from '../api/client';
import { getSlaSummary } from '../api/dashboard';
import ErrorMessage from '../components/ErrorMessage';
import Loading from '../components/Loading';
import StatCard from '../components/StatCard';
import { useSession } from '../hooks/useSession';
import { PRIORITIES, PRIORITY_LABELS, type SlaSummary } from '../types/ticket';

interface Loaded {
  key: number;
  data?: SlaSummary;
  error?: string;
  at?: Date;
}

const SLA_DAYS = { HIGH: 1, MEDIUM: 3, LOW: 5 } as const;

/** SLA overview: open, overdue, due today, overdue by priority (spec 001 US2, FR-008). */
export default function DashboardPage() {
  const isAgent = useSession()?.user.role === 'AGENT';
  const [reloadKey, setReloadKey] = useState(0);
  const [state, setState] = useState<Loaded | null>(null);

  useEffect(() => {
    let ignore = false;
    getSlaSummary()
      .then((data) => {
        if (!ignore) setState({ key: reloadKey, data, at: new Date() });
      })
      .catch((err: unknown) => {
        if (!ignore) setState({ key: reloadKey, error: errorMessage(err) });
      });
    return () => {
      ignore = true;
    };
  }, [reloadKey]);

  const loading = state?.key !== reloadKey;

  function renderBody() {
    if (loading) return <Loading label="Loading SLA overview…" />;
    if (state?.error || !state?.data) {
      return (
        <ErrorMessage
          message={state?.error ?? 'Could not load the dashboard.'}
          onRetry={() => setReloadKey((k) => k + 1)}
        />
      );
    }
    const data = state.data;
    const maxOverdue = Math.max(1, ...PRIORITIES.map((p) => data.overdue_by_priority[p]));
    return (
      <>
        <div className="stat-grid">
          <StatCard label="Open" value={data.open} hint="Open or in progress" />
          <StatCard
            label="Overdue"
            value={data.overdue}
            hint="Past the SLA due date"
            tone={data.overdue > 0 ? 'danger' : 'neutral'}
            href="#/tickets?overdue=1"
            linkLabel="Show overdue tickets"
          />
          <StatCard
            label="Due today"
            value={data.due_today}
            hint="Due before midnight (IST)"
            tone={data.due_today > 0 ? 'warning' : 'neutral'}
          />
        </div>

        <div className="panel-grid">
          <section className="panel" aria-labelledby="by-priority">
            <h2 id="by-priority">Overdue by priority</h2>
            {data.overdue === 0 ? (
              <p className="state">Nothing is overdue. All tickets are within their SLA.</p>
            ) : (
              <ul className="bar-list">
                {PRIORITIES.slice()
                  .reverse()
                  .map((p) => (
                    <li key={p}>
                      <span className="bar-label">{PRIORITY_LABELS[p]}</span>
                      <span className="bar-track" aria-hidden="true">
                        <span
                          className={`bar-fill fill-${p.toLowerCase()}`}
                          style={{ width: `${(data.overdue_by_priority[p] / maxOverdue) * 100}%` }}
                        />
                      </span>
                      <span className="bar-value">{data.overdue_by_priority[p]}</span>
                    </li>
                  ))}
              </ul>
            )}
          </section>

          <section className="panel" aria-labelledby="sla-policy">
            <h2 id="sla-policy">SLA policy</h2>
            <dl className="policy">
              {PRIORITIES.slice()
                .reverse()
                .map((p) => (
                  <div key={p}>
                    <dt>{PRIORITY_LABELS[p]}</dt>
                    <dd>
                      {SLA_DAYS[p]} business day{SLA_DAYS[p] > 1 ? 's' : ''}
                    </dd>
                  </div>
                ))}
            </dl>
            <p className="hint">Weekends are skipped. The desk works in IST (UTC+05:30).</p>
          </section>
        </div>
      </>
    );
  }

  return (
    <section>
      <div className="page-head">
        <div>
          <h1>Dashboard</h1>
          <p className="page-sub">
            SLA overview of {isAgent ? 'all tickets' : 'your tickets'}
            {state?.at && !loading && ` · updated ${state.at.toLocaleTimeString(undefined, { timeStyle: 'short' })}`}
          </p>
        </div>
        <button type="button" className="button-secondary" onClick={() => setReloadKey((k) => k + 1)}>
          Refresh
        </button>
      </div>
      {renderBody()}
    </section>
  );
}
