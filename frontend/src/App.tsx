import Layout from './components/Layout';
import { useHashRoute } from './hooks/useHashRoute';
import { useSession } from './hooks/useSession';
import DashboardPage from './pages/DashboardPage';
import LoginPage from './pages/LoginPage';
import OpsPage from './pages/OpsPage';
import TicketCreatePage from './pages/TicketCreatePage';
import TicketDetailPage from './pages/TicketDetailPage';
import TicketListPage from './pages/TicketListPage';
import './App.css';

export default function App() {
  const route = useHashRoute();
  const session = useSession();

  if (!session) {
    return (
      <main className="auth-screen">
        <LoginPage />
      </main>
    );
  }

  return (
    <Layout route={route} session={session}>
      {route.name === 'dashboard' && <DashboardPage />}
      {route.name === 'list' && (
        <TicketListPage key={route.overdue ? 'overdue' : 'all'} overdue={route.overdue} />
      )}
      {route.name === 'new' && <TicketCreatePage />}
      {route.name === 'ops' && session.user.role === 'AGENT' && <OpsPage />}
      {route.name === 'ops' && session.user.role !== 'AGENT' && (
        <section className="page">
          <h1>Ops is for agents</h1>
          <a href="#/dashboard">Go to the dashboard</a>
        </section>
      )}
      {route.name === 'detail' && <TicketDetailPage key={route.id} id={route.id} />}
      {route.name === 'notFound' && (
        <section className="page">
          <h1>Page not found</h1>
          <a href="#/dashboard">Go to the dashboard</a>
        </section>
      )}
    </Layout>
  );
}
