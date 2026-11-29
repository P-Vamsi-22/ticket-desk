import {
  PRIORITIES,
  PRIORITY_LABELS,
  STATUSES,
  STATUS_LABELS,
  type TicketPriority,
  type TicketStatus,
} from '../types/ticket';

interface TicketFiltersProps {
  status: TicketStatus | '';
  priority: TicketPriority | '';
  onStatusChange: (status: TicketStatus | '') => void;
  onPriorityChange: (priority: TicketPriority | '') => void;
}

export default function TicketFilters({
  status,
  priority,
  onStatusChange,
  onPriorityChange,
}: TicketFiltersProps) {
  return (
    <div className="filters">
      <div className="field">
        <label htmlFor="filter-status">Status</label>
        <select
          id="filter-status"
          value={status}
          onChange={(event) => onStatusChange(event.target.value as TicketStatus | '')}
        >
          <option value="">All statuses</option>
          {STATUSES.map((value) => (
            <option key={value} value={value}>
              {STATUS_LABELS[value]}
            </option>
          ))}
        </select>
      </div>
      <div className="field">
        <label htmlFor="filter-priority">Priority</label>
        <select
          id="filter-priority"
          value={priority}
          onChange={(event) => onPriorityChange(event.target.value as TicketPriority | '')}
        >
          <option value="">All priorities</option>
          {PRIORITIES.map((value) => (
            <option key={value} value={value}>
              {PRIORITY_LABELS[value]}
            </option>
          ))}
        </select>
      </div>
    </div>
  );
}
