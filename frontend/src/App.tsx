import { setSession } from './api/session';
import { useHashRoute } from './hooks/useHashRoute';
import { useSession } from './hooks/useSession';
import LoginPage from './pages/LoginPage';
import TicketCreatePage from './pages/TicketCreatePage';
import TicketDetailPage from './pages/TicketDetailPage';
import TicketListPage from './pages/TicketListPage';
import { ROLE_LABELS } from './types/auth';
import './App.css';

export default function App() {
  const route = useHashRoute();
  const session = useSession();

  return (
    <>
      <header className="site-header">
        <div className="container header-inner">
          <a className="brand" href="#/">
            Ticket Desk
          </a>
          {session && (
            <div className="header-right">
              <nav aria-label="Main">
                <a href="#/" aria-current={route.name === 'list' ? 'page' : undefined}>
                  Tickets
                </a>
                <a href="#/tickets/new" aria-current={route.name === 'new' ? 'page' : undefined}>
                  New ticket
                </a>
              </nav>
              <span className="user-chip">
                {session.user.name} · {ROLE_LABELS[session.user.role]}
              </span>
              <button type="button" className="button-secondary" onClick={() => setSession(null)}>
                Log out
              </button>
            </div>
          )}
        </div>
      </header>
      <main className="container">
        {!session && <LoginPage />}
        {session && route.name === 'list' && <TicketListPage />}
        {session && route.name === 'new' && <TicketCreatePage />}
        {session && route.name === 'detail' && <TicketDetailPage key={route.id} id={route.id} />}
        {session && route.name === 'notFound' && (
          <section>
            <h1>Page not found</h1>
            <a href="#/">Go to tickets</a>
          </section>
        )}
      </main>
    </>
  );
}
