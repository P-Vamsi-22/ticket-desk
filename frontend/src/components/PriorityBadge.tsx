import { PRIORITY_LABELS, type TicketPriority } from '../types/ticket';

export default function PriorityBadge({ priority }: { priority: TicketPriority }) {
  return (
    <span className={`badge priority-${priority.toLowerCase()}`}>
      {PRIORITY_LABELS[priority]} priority
    </span>
  );
}
