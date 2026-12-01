import type { CurrentUser } from '../types/auth';
import { request } from './client';

// GET /users/{id} is allowed for yourself or for an agent (403 otherwise), so names are
// best-effort: one request per user, cached for the page session.
const cache = new Map<number, Promise<CurrentUser | null>>();

export function getUserName(id: number): Promise<CurrentUser | null> {
  let hit = cache.get(id);
  if (!hit) {
    hit = request<CurrentUser>(`/users/${id}`).catch(() => null);
    cache.set(id, hit);
  }
  return hit;
}
