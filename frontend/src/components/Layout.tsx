import type { ReactNode } from 'react';
import type { Route } from '../hooks/useHashRoute';
import type { Session } from '../types/auth';
import TopBar from './TopBar';

/** App shell after login: top bar + content column. */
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
      <TopBar route={route} session={session} />
      <main id="main" className="app-main" tabIndex={-1}>
        {children}
      </main>
    </div>
  );
}
