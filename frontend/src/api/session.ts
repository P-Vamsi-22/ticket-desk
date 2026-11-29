import type { Session } from '../types/auth';

// The login token lives in sessionStorage: it survives a page refresh but is gone when the tab closes.
// It is readable by JavaScript, so an XSS bug could steal it - see the threat list (React escapes all
// output, we never use dangerouslySetInnerHTML, and the token expires after 30 minutes).
const KEY = 'ticket-ui.session';
const listeners = new Set<() => void>();
let current: Session | null = load();

function load(): Session | null {
  try {
    const raw = sessionStorage.getItem(KEY);
    if (!raw) return null;
    const parsed = JSON.parse(raw) as Partial<Session>;
    return typeof parsed.token === 'string' && parsed.user ? (parsed as Session) : null;
  } catch {
    return null;
  }
}

export function getSession(): Session | null {
  return current;
}

export function setSession(session: Session | null): void {
  current = session;
  try {
    if (session) sessionStorage.setItem(KEY, JSON.stringify(session));
    else sessionStorage.removeItem(KEY);
  } catch {
    // storage blocked (private mode) - keep the session in memory only
  }
  listeners.forEach((listener) => listener());
}

export function subscribeSession(listener: () => void): () => void {
  listeners.add(listener);
  return () => {
    listeners.delete(listener);
  };
}
