export type TicketStatus = 'OPEN' | 'IN_PROGRESS' | 'RESOLVED' | 'CLOSED';
export type TicketPriority = 'LOW' | 'MEDIUM' | 'HIGH';

export const STATUSES: TicketStatus[] = ['OPEN', 'IN_PROGRESS', 'RESOLVED', 'CLOSED'];
export const PRIORITIES: TicketPriority[] = ['LOW', 'MEDIUM', 'HIGH'];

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
  created_by: number;
  created_at: string;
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
}

export type TicketUpdate = Partial<Pick<Ticket, 'title' | 'description' | 'status' | 'priority'>>;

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
