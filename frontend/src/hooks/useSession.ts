import { useSyncExternalStore } from 'react';
import { getSession, subscribeSession } from '../api/session';
import type { Session } from '../types/auth';

/** The logged-in user + token, or null. Re-renders when someone logs in or out. */
export function useSession(): Session | null {
  return useSyncExternalStore(subscribeSession, getSession);
}
