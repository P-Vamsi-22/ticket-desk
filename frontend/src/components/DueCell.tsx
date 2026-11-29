import type { Ticket } from '../types/ticket';
import { formatDate, formatRelative } from '../utils/format';
import OverdueBadge from './OverdueBadge';

const CLOSED = new Set(['RESOLVED', 'CLOSED']);

/** Due date (local time) + how far away it is, and the Overdue badge from the API (FR-007). */
export default function DueCell({ ticket }: { ticket: Pick<Ticket, 'due_at' | 'is_overdue' | 'status'> }) {
  return (
    <span className="due">
      <time dateTime={ticket.due_at}>{formatDate(ticket.due_at)}</time>
      {ticket.is_overdue ? (
        <OverdueBadge />
      ) : (
        !CLOSED.has(ticket.status) && <span className="due-relative">{formatRelative(ticket.due_at)}</span>
      )}
    </span>
  );
}
