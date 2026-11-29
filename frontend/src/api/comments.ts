import type { Comment, NewComment } from '../types/ticket';
import { request } from './client';

export function listComments(ticketId: number): Promise<Comment[]> {
  return request<Comment[]>(`/tickets/${ticketId}/comments`);
}

export function addComment(ticketId: number, data: NewComment): Promise<Comment> {
  return request<Comment>(`/tickets/${ticketId}/comments`, {
    method: 'POST',
    body: JSON.stringify(data),
  });
}
