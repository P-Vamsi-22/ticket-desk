import type {
  NewTicket,
  Ticket,
  TicketPage,
  TicketPriority,
  TicketStatus,
  TicketUpdate,
} from '../types/ticket';
import { request } from './client';

export interface TicketQuery {
  page: number;
  size: number;
  status: TicketStatus | '';
  priority: TicketPriority | '';
  /** true = only overdue tickets (spec 001 FR-010). */
  overdue?: boolean;
}

export function listTickets(query: TicketQuery): Promise<TicketPage> {
  const params = new URLSearchParams({ page: String(query.page), size: String(query.size) });
  if (query.status) params.set('status', query.status);
  if (query.priority) params.set('priority', query.priority);
  if (query.overdue) params.set('overdue', 'true');
  return request<TicketPage>(`/tickets?${params.toString()}`);
}

export function getTicket(id: number): Promise<Ticket> {
  return request<Ticket>(`/tickets/${id}`);
}

export function createTicket(data: NewTicket): Promise<Ticket> {
  return request<Ticket>('/tickets', { method: 'POST', body: JSON.stringify(data) });
}

export function updateTicket(id: number, data: TicketUpdate): Promise<Ticket> {
  return request<Ticket>(`/tickets/${id}`, { method: 'PATCH', body: JSON.stringify(data) });
}
