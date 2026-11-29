import { useSyncExternalStore } from 'react';

export type Route =
  | { name: 'list' }
  | { name: 'new' }
  | { name: 'detail'; id: number }
  | { name: 'notFound' };

function subscribe(onChange: () => void) {
  window.addEventListener('hashchange', onChange);
  return () => window.removeEventListener('hashchange', onChange);
}

function getPath(): string {
  return window.location.hash.slice(1) || '/';
}

export function parseRoute(path: string): Route {
  if (path === '/' || path === '/tickets') return { name: 'list' };
  if (path === '/tickets/new') return { name: 'new' };
  const match = /^\/tickets\/(\d+)$/.exec(path);
  if (match) return { name: 'detail', id: Number(match[1]) };
  return { name: 'notFound' };
}

/** Tiny hash router (#/, #/tickets/new, #/tickets/5) – no extra dependency. */
export function useHashRoute(): Route {
  return parseRoute(useSyncExternalStore(subscribe, getPath));
}

export function navigate(path: string) {
  window.location.hash = path;
}
