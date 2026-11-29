import type { SlaSummary } from '../types/ticket';
import { request } from './client';

/** SLA counts for the dashboard, already scoped to the logged-in user by the API. */
export function getSlaSummary(): Promise<SlaSummary> {
  return request<SlaSummary>('/dashboard/sla');
}
