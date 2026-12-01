import { useEffect, useState } from 'react';
import { errorMessage } from '../api/client';
import { getSlaSummary } from '../api/dashboard';
import { listTickets } from '../api/tickets';
import DueLine from '../components/DueLine';
import ErrorMessage from '../components/ErrorMessage';
import Loading from '../components/Loading';
import StatCard from '../components/StatCard';
import { useSession } from '../hooks/useSession';
import { PRIORITIES, PRIORITY_LABELS, type SlaSummary, type Ticket } from '../types/ticket';

interface Loaded {
  key: number;
  summary?: SlaSummary;
  open?: Ticket[];
  more?: boolean;
  error?: string;
  at?: number;
}

const OPEN = new Set(['OPEN', 'IN_PROGRESS']);
const MAX_ON_LINE = 100; // API page size limit; the counts above always cover every ticket

/** SLA overview: counts (spec 001 US2, FR-008) + open tickets on the due line. */
export default function DashboardPage() {
  const isAgent = useSession()?.user.role === 'AGENT';
  const [reloadKey, setReloadKey] = useState(0);
  const [state, setState] = useState<Loaded | null>(null);

  useEffect(() => {
    let ignore = false;
    Promise.all([getSlaSummary(), listTickets({ page: 1, size: MAX_ON_LINE, status: '', priority: '' })])
      .then(([summary, page]) => {
        if (ignore) return;
        const open = page.items.filter((t) => OPEN.has(t.status));
        setState({ key: reloadKey, summary, open, more: page.total > page.items.length, at: Date.now() });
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
    if (loading) return <Loading label="Loading the dashboard…" />;
    if (state?.error || !state?.summary || !state.open) {
      return (
        <ErrorMessage
          message={state?.error ?? 'Could not load the dashboard.'}
          onRetry={() => setReloadKey((k) => k + 1)}
        />
      );
    }
    const data = state.summary;
    const byPriority = PRIORITIES.slice()
      .reverse()
      .filter((p) => data.overdue_by_priority[p] > 0)
      .map((p) => `${data.overdue_by_priority[p]} ${PRIORITY_LABELS[p].toLowerCase()}`)
      .join(', ');

    return (
      <>
        <div className="stat-grid">
          <StatCard
            label="Overdue"
            value={data.overdue}
            hint={data.overdue > 0 ? byPriority : 'Nothing is past its SLA'}
            tone={data.overdue > 0 ? 'danger' : 'neutral'}
            href="#/tickets?overdue=1"
            linkLabel={data.overdue > 0 ? `${byPriority}. Show overdue tickets` : 'Show overdue tickets'}
          />
          <StatCard
            label="Due today"
            value={data.due_today}
            hint="Before midnight IST"
            tone={data.due_today > 0 ? 'warning' : 'neutral'}
          />
          <StatCard label="Open" value={data.open} hint="Open or in progress" />
        </div>

        <section className="dueline-section" aria-labelledby="dueline-heading">
          <h2 id="dueline-heading">Due line</h2>
          <p className="section-note">
            Open {isAgent ? 'tickets' : 'tickets you raised'}, placed on the day their SLA runs out.
            {state.more && ` Showing the first ${MAX_ON_LINE}.`}
          </p>
          <DueLine tickets={state.open} now={state.at ?? 0} />
        </section>

        <p className="policy-line">
          SLA: high priority 1 business day, medium 3, low 5. Saturdays and Sundays are not counted. Times
          follow IST.
        </p>
      </>
    );
  }

  return (
    <section className="page">
      <div className="page-head">
        <div>
          <h1>Dashboard</h1>
          <p className="page-sub">
            {isAgent ? 'All open tickets in the desk' : 'Your open tickets'}
            {state?.at && !loading &&
              `, updated ${new Date(state.at).toLocaleTimeString(undefined, { timeStyle: 'short' })}`}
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
