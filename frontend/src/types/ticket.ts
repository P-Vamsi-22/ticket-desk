export type TicketStatus = 'OPEN' | 'IN_PROGRESS' | 'RESOLVED' | 'CLOSED';
export type TicketPriority = 'LOW' | 'MEDIUM' | 'HIGH';
/** Fixed category list (spec 003 FR-001). null on a ticket = "Uncategorised". */
export type TicketCategory = 'ACCESS' | 'BUG' | 'FEATURE' | 'BILLING' | 'HOWTO' | 'OTHER';

export const STATUSES: TicketStatus[] = ['OPEN', 'IN_PROGRESS', 'RESOLVED', 'CLOSED'];
export const PRIORITIES: TicketPriority[] = ['LOW', 'MEDIUM', 'HIGH'];

export const CATEGORIES: TicketCategory[] = ['ACCESS', 'BUG', 'FEATURE', 'BILLING', 'HOWTO', 'OTHER'];

export const CATEGORY_LABELS: Record<TicketCategory, string> = {
  ACCESS: 'Access & login',
  BUG: 'Bug',
  FEATURE: 'Feature request',
  BILLING: 'Billing',
  HOWTO: 'How-to question',
  OTHER: 'Other',
};

export const STATUS_LABELS: Record<TicketStatus, string> = {
  OPEN: 'Open',
  IN_PROGRESS: 'In progress',
  RESOLVED: 'Resolved',
  CLOSED: 'Closed',
};

export const PRIORITY_LABELS: Record<TicketPriority, string> = {
  LOW: 'Low',
  MEDIUM: 'Medium',
  HIGH: 'High',
};

// Same rules as the API (Day 9/10): used only for the hint text; the server decides.
export const NEXT_STATUSES: Record<TicketStatus, TicketStatus[]> = {
  OPEN: ['IN_PROGRESS'],
  IN_PROGRESS: ['RESOLVED'],
  RESOLVED: ['CLOSED', 'IN_PROGRESS'],
  CLOSED: [],
};

export interface Ticket {
  id: number;
  title: string;
  description: string;
  status: TicketStatus;
  priority: TicketPriority;
  category: TicketCategory | null;
  created_by: number;
  created_at: string;
  /** SLA due date, UTC ISO string set by the server (spec 001 FR-001, FR-006). */
  due_at: string;
  /** Computed by the server: open and past due (FR-005). Never recalculated in the UI. */
  is_overdue: boolean;
}

export interface TicketPage {
  items: Ticket[];
  total: number;
  page: number;
  size: number;
}

// No created_by: the API takes the owner from the login token.
export interface NewTicket {
  title: string;
  description: string;
  priority: TicketPriority;
  category: TicketCategory | null;
  /** The AI suggestion this was saved from; the server records accepted/overridden (spec 003). */
  triage_suggestion_id?: number;
}

export type TicketUpdate = Partial<
  Pick<Ticket, 'title' | 'description' | 'status' | 'priority' | 'category'>
> & { triage_suggestion_id?: number };

/** POST /triage/suggest and /tickets/{id}/triage (spec 003 contracts/api.md). */
export interface TriageSuggestion {
  suggestion_id: number;
  source: 'ai' | 'fallback';
  category: TicketCategory | null;
  priority: TicketPriority | null;
  reason: string | null;
  /** Draft reply – agent triage only. */
  reply: string | null;
  /** Manual-triage message when source is 'fallback'. */
  message: string | null;
  model: string | null;
  latency_ms: number;
}

export interface Comment {
  id: number;
  ticket_id: number;
  author_id: number;
  body: string;
  created_at: string;
}

// No author_id: the API takes the author from the login token.
export interface NewComment {
  body: string;
}

/** GET /dashboard/sla – counts for the tickets the user may see (spec 001 FR-008). */
export interface SlaSummary {
  open: number;
  overdue: number;
  due_today: number;
  overdue_by_priority: Record<TicketPriority, number>;
}

// Spec 006: knowledge-base search
export interface SimilarTicket {
  id: number;
  title: string;
  status: 'RESOLVED' | 'CLOSED';
  priority: TicketPriority;
  category: TicketCategory | null;
  score: number; // cosine similarity 0..1
  resolution: string | null;
}

export interface SimilarTickets {
  source: 'ai' | 'unavailable';
  items: SimilarTicket[];
  latency_ms: number;
}
