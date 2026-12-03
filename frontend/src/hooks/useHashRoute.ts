import { useSyncExternalStore } from 'react';

export type Route =
  | { name: 'dashboard' }
  | { name: 'list'; overdue: boolean }
  | { name: 'new' }
  | { name: 'detail'; id: number }
  | { name: 'ops' }
  | { name: 'notFound' };

function subscribe(onChange: () => void) {
  window.addEventListener('hashchange', onChange);
  return () => window.removeEventListener('hashchange', onChange);
}

function getPath(): string {
  return window.location.hash.slice(1) || '/';
}

export function parseRoute(hashPath: string): Route {
  const [path, queryString = ''] = hashPath.split('?');
  const query = new URLSearchParams(queryString);
  if (path === '/' || path === '/dashboard') return { name: 'dashboard' };
  if (path === '/tickets') return { name: 'list', overdue: query.get('overdue') === '1' };
  if (path === '/tickets/new') return { name: 'new' };
  if (path === '/ops') return { name: 'ops' };
  const match = /^\/tickets\/(\d+)$/.exec(path);
  if (match) return { name: 'detail', id: Number(match[1]) };
  return { name: 'notFound' };
}

/** Tiny hash router (#/dashboard, #/tickets?overdue=1, #/tickets/5) – no extra dependency. */
export function useHashRoute(): Route {
  return parseRoute(useSyncExternalStore(subscribe, getPath));
}

export function navigate(path: string) {
  window.location.hash = path;
}
