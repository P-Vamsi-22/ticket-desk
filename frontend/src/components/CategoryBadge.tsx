import { CATEGORY_LABELS, type TicketCategory } from '../types/ticket';

/** Category as plain text; "Uncategorised" for tickets created before AI triage (spec 003 FR-001). */
export default function CategoryBadge({ category }: { category: TicketCategory | null }) {
  return (
    <span className={`category${category ? '' : ' is-none'}`}>
      {category ? CATEGORY_LABELS[category] : 'Uncategorised'}
    </span>
  );
}
