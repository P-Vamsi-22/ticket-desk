import { useEffect, useState } from 'react';
import { errorMessage } from '../api/client';
import { getSimilarTickets } from '../api/kb';
import type { SimilarTickets as Result } from '../types/ticket';
import StatusBadge from './StatusBadge';

/**
 * Spec 006: "Similar resolved tickets" – the 3 closest resolved tickets by meaning, with a match
 * score and how each was fixed. Read-only; the ticket page works the same if this fails.
 */
export default function SimilarTickets({ ticketId }: { ticketId: number }) {
  const [state, setState] = useState<{ id: number; result?: Result; error?: string } | null>(null);

  useEffect(() => {
    let cancelled = false;
    getSimilarTickets(ticketId)
      .then((result) => !cancelled && setState({ id: ticketId, result }))
      .catch((err) => !cancelled && setState({ id: ticketId, error: errorMessage(err) }));
    return () => {
      cancelled = true;
    };
  }, [ticketId]);

  const loading = state === null || state.id !== ticketId;
  const result = loading ? undefined : state.result;

  return (
    <section className="similar" aria-labelledby="similar-heading">
      <h2 id="similar-heading" className="side-heading">
        Similar resolved tickets
      </h2>
      {loading && <p className="hint">Looking for similar tickets…</p>}
      {!loading && state.error && <p className="hint">Suggestions could not be loaded: {state.error}</p>}
      {result?.source === 'unavailable' && (
        <p className="hint">Suggestions are unavailable right now.</p>
      )}
      {result?.source === 'ai' && result.items.length === 0 && (
        <p className="hint">No similar resolved tickets yet.</p>
      )}
      {result?.source === 'ai' && result.items.length > 0 && (
        <ol className="similar-list">
          {result.items.map((item) => (
            <li key={item.id} className="similar-item">
              <div className="similar-top">
                <a href={`#/tickets/${item.id}`}>
                  #{item.id} {item.title}
                </a>
                <span className="similar-score" aria-label={`${Math.round(item.score * 100)} percent match`}>
                  {Math.round(item.score * 100)}% match
                </span>
              </div>
              <StatusBadge status={item.status} />
              {item.resolution && <p className="similar-fix">Fix: {item.resolution}</p>}
            </li>
          ))}
        </ol>
      )}
    </section>
  );
}
