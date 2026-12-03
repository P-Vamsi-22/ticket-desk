import { useEffect, useState } from 'react';
import { errorMessage } from '../api/client';
import { getOpsSummary, type OpsSummary } from '../api/ops';
import ErrorMessage from '../components/ErrorMessage';
import Loading from '../components/Loading';
import StatCard from '../components/StatCard';

interface Loaded {
  key: number;
  data?: OpsSummary;
  error?: string;
}

const ms = (v: number | null) => (v === null ? '–' : `${v} ms`);
const usd = (v: number) => `$${v < 0.01 && v > 0 ? v.toFixed(4) : v.toFixed(2)}`;
const pct = (v: number) => `${(v * 100).toFixed(1)}%`;
const n = (v: number) => v.toLocaleString();

/** Ops dashboard (spec 007): requests, errors, latency and LLM cost per day, for agents. */
export default function OpsPage() {
  const [reloadKey, setReloadKey] = useState(0);
  const [state, setState] = useState<Loaded | null>(null);

  useEffect(() => {
    let ignore = false;
    getOpsSummary(7)
      .then((data) => !ignore && setState({ key: reloadKey, data }))
      .catch((err: unknown) => !ignore && setState({ key: reloadKey, error: errorMessage(err) }));
    return () => {
      ignore = true;
    };
  }, [reloadKey]);

  function renderBody() {
    if (state?.key !== reloadKey) return <Loading label="Loading ops data…" />;
    if (state.error || !state.data) {
      return (
        <ErrorMessage message={state.error ?? 'Could not load ops data.'} onRetry={() => setReloadKey((k) => k + 1)} />
      );
    }
    const { days, slowest_routes: routes, price_input_per_m: pin, price_output_per_m: pout } = state.data;
    const today = days[days.length - 1];
    const weekCost = days.reduce((sum, d) => sum + d.llm_cost_usd, 0);
    const weekErrors = days.reduce((sum, d) => sum + d.errors_5xx, 0);

    return (
      <>
        <div className="stat-grid">
          <StatCard
            label="Server errors today"
            value={today.errors_5xx}
            hint={`${pct(today.error_rate)} of ${n(today.requests)} requests · ${weekErrors} in 7 days`}
            tone={today.errors_5xx > 0 ? 'danger' : 'neutral'}
          />
          <StatCard label="p95 latency today" value={ms(today.p95_ms)} hint={`Median ${ms(today.p50_ms)}`} />
          <StatCard
            label="LLM cost today"
            value={usd(today.llm_cost_usd)}
            hint={`${today.llm_calls} AI calls · ${usd(weekCost)} in 7 days`}
          />
        </div>

        <section className="ops-section" aria-labelledby="ops-days">
          <h2 id="ops-days">Last 7 days</h2>
          <div className="table-wrap">
            <table className="ticket-table ops-table">
              <thead>
                <tr>
                  <th scope="col">Day (UTC)</th>
                  <th scope="col">Requests</th>
                  <th scope="col">5xx</th>
                  <th scope="col">4xx</th>
                  <th scope="col">p50</th>
                  <th scope="col">p95</th>
                  <th scope="col">AI calls</th>
                  <th scope="col">Tokens in / out</th>
                  <th scope="col">LLM cost</th>
                </tr>
              </thead>
              <tbody>
                {days
                  .slice()
                  .reverse()
                  .map((d) => (
                    <tr key={d.day}>
                      <td>{d.day}</td>
                      <td>{n(d.requests)}</td>
                      <td className={d.errors_5xx > 0 ? 'ops-bad' : undefined}>{d.errors_5xx}</td>
                      <td>{d.errors_4xx}</td>
                      <td>{ms(d.p50_ms)}</td>
                      <td>{ms(d.p95_ms)}</td>
                      <td>{d.llm_calls}</td>
                      <td>
                        {n(d.llm_input_tokens)} / {n(d.llm_output_tokens)}
                      </td>
                      <td>{usd(d.llm_cost_usd)}</td>
                    </tr>
                  ))}
              </tbody>
            </table>
          </div>
        </section>

        <section className="ops-section" aria-labelledby="ops-routes">
          <h2 id="ops-routes">Slowest endpoints (p95)</h2>
          {routes.length === 0 ? (
            <p className="section-note">No requests recorded yet.</p>
          ) : (
            <div className="table-wrap">
              <table className="ticket-table ops-table">
                <thead>
                  <tr>
                    <th scope="col">Endpoint</th>
                    <th scope="col">Requests</th>
                    <th scope="col">5xx</th>
                    <th scope="col">p95</th>
                  </tr>
                </thead>
                <tbody>
                  {routes.map((r) => (
                    <tr key={r.route}>
                      <td>
                        <code>{r.route}</code>
                      </td>
                      <td>{n(r.requests)}</td>
                      <td className={r.errors_5xx > 0 ? 'ops-bad' : undefined}>{r.errors_5xx}</td>
                      <td>{ms(r.p95_ms)}</td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          )}
        </section>

        <p className="policy-line">
          Cost uses ${pin} per million input tokens and ${pout} per million output tokens (LLM_PRICE_INPUT_PER_M /
          LLM_PRICE_OUTPUT_PER_M). Traces for single requests are in Jaeger.
        </p>
      </>
    );
  }

  return (
    <section className="page">
      <div className="page-head">
        <div>
          <h1>Ops</h1>
          <p className="page-sub">Errors, latency and AI cost for the whole desk</p>
        </div>
        <button type="button" className="button-secondary" onClick={() => setReloadKey((k) => k + 1)}>
          Refresh
        </button>
      </div>
      {renderBody()}
    </section>
  );
}
