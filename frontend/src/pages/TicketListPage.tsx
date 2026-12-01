import { useEffect, useState } from 'react';
import { errorMessage } from '../api/client';
import { listTickets } from '../api/tickets';
import { navigate } from '../hooks/useHashRoute';
import { useSession } from '../hooks/useSession';
import ErrorMessage from '../components/ErrorMessage';
import Loading from '../components/Loading';
import Pagination from '../components/Pagination';
import TicketFilters from '../components/TicketFilters';
import TicketTable from '../components/TicketTable';
import type { TicketPage, TicketPriority, TicketStatus } from '../types/ticket';

const PAGE_SIZE = 10;

interface Result {
  query: string;
  data?: TicketPage;
  error?: string;
}

/** `overdue` comes from the URL (#/tickets?overdue=1) so the dashboard can link to it (FR-010). */
export default function TicketListPage({ overdue }: { overdue: boolean }) {
  const [status, setStatus] = useState<TicketStatus | ''>('');
  const [priority, setPriority] = useState<TicketPriority | ''>('');
  const [page, setPage] = useState(1);
  const [reloadKey, setReloadKey] = useState(0);
  const [result, setResult] = useState<Result | null>(null);
  const isAgent = useSession()?.user.role === 'AGENT';

  // Each combination of filters/page is one "query"; loading = no result for it yet.
  const query = `${page}|${status}|${priority}|${overdue}|${reloadKey}`;

  useEffect(() => {
    let ignore = false;
    listTickets({ page, size: PAGE_SIZE, status, priority, overdue })
      .then((data) => {
        if (!ignore) setResult({ query, data });
      })
      .catch((err: unknown) => {
        if (!ignore) setResult({ query, error: errorMessage(err) });
      });
    return () => {
      ignore = true;
    };
  }, [query, page, status, priority, overdue]);

  const loading = result?.query !== query;

  function renderContent() {
    if (loading) return <Loading label="Loading tickets…" />;
    if (result?.error) {
      return <ErrorMessage message={result.error} onRetry={() => setReloadKey((k) => k + 1)} />;
    }
    if (!result?.data || result.data.items.length === 0) {
      return (
        <p className="state">
          {overdue && !status && !priority
            ? 'Nothing is overdue. Every open ticket is within its SLA.'
            : status || priority || overdue
              ? 'No tickets match these filters. Clear a filter to see more.'
              : 'No tickets yet. Use New ticket to raise the first one.'}
        </p>
      );
    }
    return (
      <>
        <TicketTable tickets={result.data.items} />
        <Pagination page={page} size={PAGE_SIZE} total={result.data.total} onPageChange={setPage} />
      </>
    );
  }

  return (
    <section className="page">
      <div className="page-head">
        <div>
          <h1>{overdue ? 'Overdue tickets' : isAgent ? 'All tickets' : 'My tickets'}</h1>
          <p className="page-sub">
            {overdue
              ? 'Open tickets past their SLA due date.'
              : isAgent
                ? 'Every ticket in the desk.'
                : 'Tickets you raised.'}
          </p>
        </div>
      </div>
      <TicketFilters
        status={status}
        priority={priority}
        onStatusChange={(value) => {
          setStatus(value);
          setPage(1);
        }}
        onPriorityChange={(value) => {
          setPriority(value);
          setPage(1);
        }}
        overdue={overdue}
        onOverdueChange={(value) => navigate(value ? '/tickets?overdue=1' : '/tickets')}
      />
      {renderContent()}
    </section>
  );
}
