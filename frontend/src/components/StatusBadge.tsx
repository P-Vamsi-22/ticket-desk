import { STATUS_LABELS, type TicketStatus } from '../types/ticket';

/** Status as a small dot + word; the word carries the meaning. */
export default function StatusBadge({ status }: { status: TicketStatus }) {
  return (
    <span className={`status status-${status.toLowerCase().replace('_', '-')}`}>
      <span className="status-dot" aria-hidden="true" />
      {STATUS_LABELS[status]}
    </span>
  );
}
