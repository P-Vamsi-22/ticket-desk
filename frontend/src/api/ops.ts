import { request } from './client';

export interface OpsDay {
  day: string;
  requests: number;
  errors_5xx: number;
  errors_4xx: number;
  error_rate: number;
  p50_ms: number | null;
  p95_ms: number | null;
  llm_calls: number;
  llm_input_tokens: number;
  llm_output_tokens: number;
  llm_cost_usd: number;
}

export interface OpsRoute {
  route: string;
  requests: number;
  errors_5xx: number;
  p95_ms: number | null;
}

export interface OpsSummary {
  days: OpsDay[];
  slowest_routes: OpsRoute[];
  price_input_per_m: number;
  price_output_per_m: number;
}

/** Errors, latency and LLM cost per day (spec 007). Agents only. */
export function getOpsSummary(days = 7): Promise<OpsSummary> {
  return request<OpsSummary>(`/ops/summary?days=${days}`);
}
