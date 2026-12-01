import type { TriageSuggestion } from '../types/ticket';
import { request, streamText } from './client';

/** Category + priority for a ticket that is being written (spec 003 US1). Any logged-in user. */
export function suggestTriage(title: string, description: string): Promise<TriageSuggestion> {
  return request<TriageSuggestion>('/triage/suggest', {
    method: 'POST',
    body: JSON.stringify({ title, description }),
  });
}

/** Category, priority and a draft reply for an existing ticket (US2). Agents only. */
export function triageTicket(ticketId: number): Promise<TriageSuggestion> {
  return request<TriageSuggestion>(`/tickets/${ticketId}/triage`, { method: 'POST' });
}

/** Draft reply, streamed word by word (US6). Rejects with ApiError 503 when the AI is unavailable. */
export function streamReply(
  ticketId: number,
  onText: (piece: string) => void,
  signal?: AbortSignal,
): Promise<string> {
  return streamText(`/tickets/${ticketId}/triage/reply/stream`, onText, signal);
}
