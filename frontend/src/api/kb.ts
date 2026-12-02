import { request } from './client';
import type { SimilarTickets } from '../types/ticket';

/** Spec 006: top 3 similar resolved tickets for a ticket (agents: all; employees: their own). */
export function getSimilarTickets(ticketId: number): Promise<SimilarTickets> {
  return request<SimilarTickets>(`/tickets/${ticketId}/similar`);
}
