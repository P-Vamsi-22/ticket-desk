import { PRIORITY_LABELS, type TicketPriority } from '../types/ticket';

const LEVEL: Record<TicketPriority, number> = { LOW: 1, MEDIUM: 2, HIGH: 3 };

/** Priority as a 3-step signal mark plus the word, so it never relies on colour alone. */
export default function PriorityBadge({ priority, compact = false }: { priority: TicketPriority; compact?: boolean }) {
  const level = LEVEL[priority];
  return (
    <span className={`priority priority-${priority.toLowerCase()}`}>
      <svg viewBox="0 0 12 12" width="12" height="12" aria-hidden="true" focusable="false">
        {[0, 1, 2].map((i) => (
          <rect
            key={i}
            x={i * 4}
            y={8 - i * 4}
            width="3"
            height={4 + i * 4}
            rx="0.75"
            className={i < level ? 'on' : 'off'}
          />
        ))}
      </svg>
      {compact ? <span className="visually-hidden">{PRIORITY_LABELS[priority]} priority</span> : `${PRIORITY_LABELS[priority]}`}
    </span>
  );
}
