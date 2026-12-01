import type { Ticket } from '../types/ticket';
import { formatOverdueBy } from '../utils/format';
import { dueColumns, istDayKey } from '../utils/istCalendar';
import PriorityBadge from './PriorityBadge';

const RANK = { HIGH: 0, MEDIUM: 1, LOW: 2 } as const;

const AlertIcon = () => (
  <svg viewBox="0 0 16 16" width="14" height="14" aria-hidden="true" focusable="false">
    <path
      fill="currentColor"
      d="M8 1a7 7 0 1 0 0 14A7 7 0 0 0 8 1Zm.75 3.5v4.25h-1.5V4.5h1.5ZM8 11.75a.9.9 0 1 1 0-1.8.9.9 0 0 1 0 1.8Z"
    />
  </svg>
);

const ClockIcon = () => (
  <svg viewBox="0 0 16 16" width="14" height="14" aria-hidden="true" focusable="false">
    <path
      fill="currentColor"
      d="M8 1a7 7 0 1 0 0 14A7 7 0 0 0 8 1Zm0 1.5a5.5 5.5 0 1 1 0 11 5.5 5.5 0 0 1 0-11Zm-.75 2V8.3l2.9 1.75.78-1.28-2.18-1.32V4.5h-1.5Z"
    />
  </svg>
);

function byUrgency(a: Ticket, b: Ticket) {
  return a.due_at.localeCompare(b.due_at) || RANK[a.priority] - RANK[b.priority];
}

/**
 * Open tickets placed on a strip of business days (docs/design.md "due line").
 * Overdue = the API's is_overdue flag; every other ticket goes in the IST day of its due_at.
 */
export default function DueLine({ tickets, now }: { tickets: Ticket[]; now: number }) {
  const columns = dueColumns(now);
  const dayIds = new Set(columns.filter((c) => c.kind === 'day').map((c) => c.id));
  const buckets = new Map<string, Ticket[]>();
  for (const ticket of tickets) {
    const day = istDayKey(ticket.due_at);
    const id = ticket.is_overdue ? 'overdue' : dayIds.has(day) ? day : 'later';
    buckets.set(id, [...(buckets.get(id) ?? []), ticket]);
  }

  return (
    <div className="dueline" role="list" aria-label="Open tickets by due day">
      {columns.map((column) => {
        if (column.kind === 'weekend') {
          return (
            <div key={column.id} className="dueline-weekend" role="listitem">
              <span>Weekend, not counted</span>
            </div>
          );
        }
        const items = (buckets.get(column.id) ?? []).sort(byUrgency);
        const title =
          column.kind === 'overdue' ? 'Overdue' : column.kind === 'later' ? 'Later' : column.isToday ? 'Today' : column.label;
        const sub = column.kind === 'day' && column.isToday ? column.label.split(', ').pop() : null;
        return (
          <section
            key={column.id}
            role="listitem"
            className={`dueline-col col-${column.kind}${column.kind === 'day' && column.isToday ? ' col-today' : ''}`}
            aria-label={`${title}: ${items.length} ticket${items.length === 1 ? '' : 's'}`}
          >
            <h3 className="dueline-head">
              {column.kind === 'overdue' && <AlertIcon />}
              {column.kind === 'day' && column.isToday && <ClockIcon />}
              <span>{title}</span>
              {sub && <span className="dueline-sub">{sub}</span>}
              <span className={`dueline-count${items.length === 0 ? ' is-zero' : ''}`}>{items.length}</span>
            </h3>
            {items.length === 0 ? (
              <p className="dueline-empty">{column.kind === 'overdue' ? 'Nothing overdue' : 'Nothing due'}</p>
            ) : (
              <ul>
                {items.map((ticket) => (
                  <li key={ticket.id}>
                    <a className="dueline-ticket" href={`#/tickets/${ticket.id}`}>
                      <span className="dueline-title">{ticket.title}</span>
                      <span className="dueline-meta">
                        <PriorityBadge priority={ticket.priority} compact />
                        <span>#{ticket.id}</span>
                        {column.kind === 'overdue' && (
                          <span className="dueline-late">
                            <span className="visually-hidden">Overdue </span>
                            {formatOverdueBy(ticket.due_at, now)}
                          </span>
                        )}
                      </span>
                    </a>
                  </li>
                ))}
              </ul>
            )}
          </section>
        );
      })}
    </div>
  );
}
