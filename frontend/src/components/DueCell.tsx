import type { Ticket } from '../types/ticket';
import { formatDate, formatOverdueBy, formatRelative } from '../utils/format';
import { isTodayIst } from '../utils/istCalendar';
import OverdueBadge from './OverdueBadge';

const CLOSED = new Set(['RESOLVED', 'CLOSED']);

/** Due date + how far away it is. Overdue comes from the API flag, never from the UI (FR-007). */
export default function DueCell({ ticket }: { ticket: Pick<Ticket, 'due_at' | 'is_overdue' | 'status'> }) {
  const open = !CLOSED.has(ticket.status);
  const dueToday = open && !ticket.is_overdue && isTodayIst(ticket.due_at);
  return (
    <span className={`due${ticket.is_overdue ? ' is-overdue' : ''}${dueToday ? ' is-today' : ''}`}>
      <time dateTime={ticket.due_at}>{formatDate(ticket.due_at)}</time>
      {ticket.is_overdue ? (
        <span className="due-note">
          <OverdueBadge /> {formatOverdueBy(ticket.due_at)}
        </span>
      ) : (
        open && <span className="due-note">{dueToday ? `Today, ${formatRelative(ticket.due_at)}` : formatRelative(ticket.due_at)}</span>
      )}
    </span>
  );
}
