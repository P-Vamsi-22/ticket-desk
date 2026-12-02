import { useEffect, useState } from 'react';
import { ApiError, errorMessage } from '../api/client';
import { addComment, listComments } from '../api/comments';
import { getTicket, updateTicket } from '../api/tickets';
import AiTriagePanel from '../components/AiTriagePanel';
import CategoryBadge from '../components/CategoryBadge';
import CommentForm from '../components/CommentForm';
import CommentList from '../components/CommentList';
import DueCell from '../components/DueCell';
import ErrorMessage from '../components/ErrorMessage';
import Loading from '../components/Loading';
import PersonName from '../components/PersonName';
import PriorityBadge from '../components/PriorityBadge';
import SimilarTickets from '../components/SimilarTickets';
import StatusBadge from '../components/StatusBadge';
import StatusChanger from '../components/StatusChanger';
import { useSession } from '../hooks/useSession';
import type { Comment, NewComment, Ticket, TicketStatus } from '../types/ticket';
import { formatDate } from '../utils/format';

interface Loaded {
  key: string;
  ticket?: Ticket;
  comments?: Comment[];
  error?: unknown;
}

export default function TicketDetailPage({ id }: { id: number }) {
  const [reloadKey, setReloadKey] = useState(0);
  const [state, setState] = useState<Loaded | null>(null);
  const [draft, setDraft] = useState({ text: '', version: 0 });
  const isAgent = useSession()?.user.role === 'AGENT';
  const key = `${id}|${reloadKey}`;

  useEffect(() => {
    let ignore = false;
    Promise.all([getTicket(id), listComments(id)])
      .then(([ticket, comments]) => {
        if (!ignore) setState({ key, ticket, comments });
      })
      .catch((error: unknown) => {
        if (!ignore) setState({ key, error });
      });
    return () => {
      ignore = true;
    };
  }, [key, id]);

  async function changeStatus(next: TicketStatus) {
    const updated = await updateTicket(id, { status: next });
    setState((prev) => (prev ? { ...prev, ticket: updated } : prev));
  }

  function takeReply(text: string) {
    setDraft((prev) => ({ text, version: prev.version + 1 }));
    document.getElementById('comment-body')?.focus();
  }

  async function addNewComment(data: NewComment) {
    const created = await addComment(id, data);
    setState((prev) => (prev ? { ...prev, comments: [...(prev.comments ?? []), created] } : prev));
  }

  if (!state || state.key !== key) return <Loading label="Loading ticket…" />;

  if (state.error) {
    if (state.error instanceof ApiError && state.error.status === 403) {
      return (
        <section className="page">
          <h1>No access</h1>
          <p className="state">This ticket belongs to someone else. You can only open your own tickets.</p>
          <a href="#/tickets">Go to all tickets</a>
        </section>
      );
    }
    if (state.error instanceof ApiError && state.error.status === 404) {
      return (
        <section className="page">
          <h1>Ticket not found</h1>
          <p className="state">{state.error.message}</p>
          <a href="#/tickets">Go to all tickets</a>
        </section>
      );
    }
    return (
      <ErrorMessage
        message={errorMessage(state.error)}
        onRetry={() => setReloadKey((k) => k + 1)}
      />
    );
  }

  const { ticket, comments = [] } = state;
  if (!ticket) return null;

  return (
    <article className="page ticket-detail">
      <a className="back-link" href="#/tickets">
        All tickets
      </a>
      <div className="detail-grid">
        <div className="detail-main">
          <p className="ticket-number">Ticket {ticket.id}</p>
          <h1>{ticket.title}</h1>
          <p className="description">{ticket.description}</p>

          <h2>
            Comments <span className="count">{comments.length}</span>
          </h2>
          <CommentList comments={comments} />
          <CommentForm key={draft.version} initialBody={draft.text} onAdd={addNewComment} />
        </div>

        <aside className="detail-side" aria-label="Ticket details">
          <dl className="sla-box">
            <div>
              <dt>Due (SLA)</dt>
              <dd>
                <DueCell ticket={ticket} />
              </dd>
            </div>
          </dl>
          <dl className="facts">
            <div>
              <dt>Status</dt>
              <dd>
                <StatusBadge status={ticket.status} />
              </dd>
            </div>
            <div>
              <dt>Priority</dt>
              <dd>
                <PriorityBadge priority={ticket.priority} />
              </dd>
            </div>
            <div>
              <dt>Category</dt>
              <dd>
                <CategoryBadge category={ticket.category} />
              </dd>
            </div>
            <div>
              <dt>Raised by</dt>
              <dd>
                <PersonName id={ticket.created_by} />
              </dd>
            </div>
            <div>
              <dt>Created</dt>
              <dd>
                <time dateTime={ticket.created_at}>{formatDate(ticket.created_at)}</time>
              </dd>
            </div>
          </dl>
          <StatusChanger key={ticket.status} current={ticket.status} onChange={changeStatus} />
          {isAgent && (
            <AiTriagePanel
              ticket={ticket}
              onApplied={(updated) => setState((prev) => (prev ? { ...prev, ticket: updated } : prev))}
              onUseReply={takeReply}
            />
          )}
          <SimilarTickets ticketId={ticket.id} />
        </aside>
      </div>
    </article>
  );
}
