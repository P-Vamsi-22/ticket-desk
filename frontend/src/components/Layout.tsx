import type { ReactNode } from 'react';
import type { Route } from '../hooks/useHashRoute';
import type { Session } from '../types/auth';
import Sidebar from './Sidebar';

/** App shell after login: sidebar + scrolling content area. */
export default function Layout({
  route,
  session,
  children,
}: {
  route: Route;
  session: Session;
  children: ReactNode;
}) {
  return (
    <div className="app-shell">
      <a className="skip-link" href="#main">
        Skip to content
      </a>
      <Sidebar route={route} session={session} />
      <main id="main" className="app-main" tabIndex={-1}>
        <div className="content">{children}</div>
      </main>
    </div>
  );
}
