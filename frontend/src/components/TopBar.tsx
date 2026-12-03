import { setSession } from '../api/session';
import type { Route } from '../hooks/useHashRoute';
import { ROLE_LABELS, type Session } from '../types/auth';

interface NavItem {
  href: string;
  label: string;
  active: (route: Route) => boolean;
  agentsOnly?: boolean;
}

const NAV: NavItem[] = [
  { href: '#/dashboard', label: 'Dashboard', active: (r) => r.name === 'dashboard' },
  { href: '#/tickets', label: 'Tickets', active: (r) => r.name === 'list' || r.name === 'detail' },
  { href: '#/ops', label: 'Ops', active: (r) => r.name === 'ops', agentsOnly: true },
];

/** Top bar: wordmark, pages, New ticket, who is logged in (spec 001 SC-002: dashboard in 1 click). */
export default function TopBar({ route, session }: { route: Route; session: Session }) {
  return (
    <header className="topbar">
      <div className="topbar-inner">
        <a className="wordmark" href="#/dashboard">
          <svg viewBox="0 0 24 24" width="22" height="22" aria-hidden="true" focusable="false">
            <path
              fill="currentColor"
              d="M4 5h16a1 1 0 0 1 1 1v3a2.5 2.5 0 0 0 0 5v3a1 1 0 0 1-1 1H4a1 1 0 0 1-1-1v-3a2.5 2.5 0 0 0 0-5V6a1 1 0 0 1 1-1Zm11 2v2h2V7h-2Zm0 4v2h2v-2h-2Zm0 4v2h2v-2h-2Z"
            />
          </svg>
          Ticket Desk
        </a>
        <nav aria-label="Main" className="topnav">
          {NAV.filter((item) => !item.agentsOnly || session.user.role === 'AGENT').map((item) => (
            <a key={item.href} href={item.href} aria-current={item.active(route) ? 'page' : undefined}>
              {item.label}
            </a>
          ))}
        </nav>
        <a
          className="button topbar-new"
          href="#/tickets/new"
          aria-current={route.name === 'new' ? 'page' : undefined}
        >
          New ticket
        </a>
        <div className="topbar-user">
          <span className="topbar-user-name">{session.user.name}</span>
          <span className="topbar-user-role">{ROLE_LABELS[session.user.role]}</span>
        </div>
        <button type="button" className="button-quiet" onClick={() => setSession(null)}>
          Log out
        </button>
      </div>
    </header>
  );
}
