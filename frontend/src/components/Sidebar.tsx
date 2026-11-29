import type { ReactNode } from 'react';
import { setSession } from '../api/session';
import type { Route } from '../hooks/useHashRoute';
import { ROLE_LABELS, type Session } from '../types/auth';

interface NavItem {
  href: string;
  label: string;
  active: (route: Route) => boolean;
  icon: ReactNode;
}

const icon = (d: string) => (
  <svg viewBox="0 0 20 20" width="18" height="18" aria-hidden="true" focusable="false">
    <path fill="currentColor" d={d} />
  </svg>
);

const NAV: NavItem[] = [
  {
    href: '#/dashboard',
    label: 'Dashboard',
    active: (r) => r.name === 'dashboard',
    icon: icon('M3 3h6v8H3V3Zm8 0h6v5h-6V3ZM3 13h6v4H3v-4Zm8-3h6v7h-6v-7Z'),
  },
  {
    href: '#/tickets',
    label: 'Tickets',
    active: (r) => r.name === 'list' || r.name === 'detail',
    icon: icon('M3 4h14v2H3V4Zm0 5h14v2H3V9Zm0 5h9v2H3v-2Z'),
  },
  {
    href: '#/tickets/new',
    label: 'New ticket',
    active: (r) => r.name === 'new',
    icon: icon('M9 3h2v6h6v2h-6v6H9v-6H3V9h6V3Z'),
  },
];

/** Left navigation: brand, pages, signed-in user and log out (spec 001 SC-002: dashboard in 1 click). */
export default function Sidebar({ route, session }: { route: Route; session: Session }) {
  const initials = session.user.name
    .split(' ')
    .map((part) => part[0])
    .join('')
    .slice(0, 2)
    .toUpperCase();

  return (
    <aside className="sidebar">
      <a className="sidebar-brand" href="#/dashboard">
        <span className="brand-mark" aria-hidden="true">
          TD
        </span>
        Ticket Desk
      </a>
      <nav aria-label="Main" className="sidebar-nav">
        {NAV.map((item) => (
          <a
            key={item.href}
            href={item.href}
            aria-current={item.active(route) ? 'page' : undefined}
          >
            {item.icon}
            <span>{item.label}</span>
          </a>
        ))}
      </nav>
      <div className="sidebar-user">
        <span className="avatar" aria-hidden="true">
          {initials}
        </span>
        <span className="sidebar-user-text">
          <span className="sidebar-user-name">{session.user.name}</span>
          <span className="sidebar-user-role">{ROLE_LABELS[session.user.role]}</span>
        </span>
        <button type="button" className="button-ghost" onClick={() => setSession(null)}>
          Log out
        </button>
      </div>
    </aside>
  );
}
