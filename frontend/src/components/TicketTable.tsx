import type { Ticket } from '../types/ticket';
import { formatDate } from '../utils/format';
import DueCell from './DueCell';
import PriorityBadge from './PriorityBadge';
import StatusBadge from './StatusBadge';

export default function TicketTable({ tickets }: { tickets: Ticket[] }) {
  return (
    <div className="table-wrap">
      <table className="ticket-table">
        <caption className="visually-hidden">Tickets</caption>
        <thead>
          <tr>
            <th scope="col">#</th>
            <th scope="col">Title</th>
            <th scope="col">Status</th>
            <th scope="col">Priority</th>
            <th scope="col">Created</th>
            <th scope="col">Due (SLA)</th>
          </tr>
        </thead>
        <tbody>
          {tickets.map((ticket) => (
            <tr key={ticket.id} className={ticket.is_overdue ? 'row-overdue' : undefined}>
              <td>{ticket.id}</td>
              <td>
                <a href={`#/tickets/${ticket.id}`}>{ticket.title}</a>
              </td>
              <td>
                <StatusBadge status={ticket.status} />
              </td>
              <td>
                <PriorityBadge priority={ticket.priority} />
              </td>
              <td className="nowrap">{formatDate(ticket.created_at)}</td>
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
