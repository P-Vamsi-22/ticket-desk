import { useEffect, useState } from 'react';
import { ApiError, errorMessage } from '../api/client';
import { addComment, listComments } from '../api/comments';
import { getTicket, updateTicket } from '../api/tickets';
import CommentForm from '../components/CommentForm';
import CommentList from '../components/CommentList';
import DueCell from '../components/DueCell';
import ErrorMessage from '../components/ErrorMessage';
import Loading from '../components/Loading';
import PriorityBadge from '../components/PriorityBadge';
import StatusBadge from '../components/StatusBadge';
import StatusChanger from '../components/StatusChanger';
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

  async function addNewComment(data: NewComment) {
    const created = await addComment(id, data);
    setState((prev) => (prev ? { ...prev, comments: [...(prev.comments ?? []), created] } : prev));
  }

  if (!state || state.key !== key) return <Loading label="Loading ticket…" />;

  if (state.error) {
    if (state.error instanceof ApiError && state.error.status === 403) {
      return (
        <section>
          <h1>No access</h1>
          <p className="state">This ticket belongs to someone else. You can only open your own tickets.</p>
          <a href="#/tickets">Back to tickets</a>
        </section>
      );
    }
    if (state.error instanceof ApiError && state.error.status === 404) {
      return (
        <section>
          <h1>Ticket not found</h1>
          <p className="state">{state.error.message}</p>
          <a href="#/tickets">Back to tickets</a>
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
    <article className="ticket-detail">
      <a className="back-link" href="#/tickets">
        ← Back to tickets
      </a>
      <h1>{ticket.title}</h1>
      <div className="badges">
        <StatusBadge status={ticket.status} />
        <PriorityBadge priority={ticket.priority} />
      </div>
      <p className="meta">
        Ticket #{ticket.id} · created by user #{ticket.created_by} · {formatDate(ticket.created_at)}
      </p>
      <dl className="sla-box">
        <div>
          <dt>Due (SLA)</dt>
          <dd>
            <DueCell ticket={ticket} />
          </dd>
        </div>
      </dl>

      <h2>Description</h2>
      <p className="description">{ticket.description}</p>

      <h2>Status</h2>
      <StatusChanger key={ticket.status} current={ticket.status} onChange={changeStatus} />

      <h2>Comments ({comments.length})</h2>
      <CommentList comments={comments} />
      <CommentForm onAdd={addNewComment} />
    </article>
  );
}
