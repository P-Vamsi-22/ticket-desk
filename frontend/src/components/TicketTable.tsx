import { CATEGORY_LABELS, type Ticket } from '../types/ticket';
import DueCell from './DueCell';
import PriorityBadge from './PriorityBadge';
import StatusBadge from './StatusBadge';

const created = new Intl.DateTimeFormat(undefined, { day: 'numeric', month: 'short' });

export default function TicketTable({ tickets }: { tickets: Ticket[] }) {
  return (
    <div className="table-wrap">
      <table className="ticket-table">
        <caption className="visually-hidden">Tickets</caption>
        <thead>
          <tr>
            <th scope="col">Ticket</th>
            <th scope="col">Status</th>
            <th scope="col">Priority</th>
            <th scope="col">Due (SLA)</th>
          </tr>
        </thead>
        <tbody>
          {tickets.map((ticket) => (
            <tr key={ticket.id} className={ticket.is_overdue ? 'row-overdue' : undefined}>
              <td className="cell-ticket">
                <a href={`#/tickets/${ticket.id}`}>{ticket.title}</a>
                <span className="cell-sub">
                  #{ticket.id}, {ticket.category ? CATEGORY_LABELS[ticket.category] : 'Uncategorised'}, created{' '}
                  {created.format(new Date(ticket.created_at))}
                </span>
              </td>
              <td>
                <StatusBadge status={ticket.status} />
              </td>
              <td>
                <PriorityBadge priority={ticket.priority} />
              </td>
              <td>
                <DueCell ticket={ticket} />
              </td>
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  );
}
