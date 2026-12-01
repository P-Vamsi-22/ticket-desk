import { useRef, useState } from 'react';
import { ApiError, errorMessage } from '../api/client';
import { updateTicket } from '../api/tickets';
import { streamReply, triageTicket } from '../api/triage';
import {
  CATEGORIES,
  CATEGORY_LABELS,
  PRIORITIES,
  PRIORITY_LABELS,
  type Ticket,
  type TicketCategory,
  type TicketPriority,
  type TriageSuggestion,
} from '../types/ticket';

interface Props {
  ticket: Ticket;
  onApplied: (ticket: Ticket) => void;
  onUseReply: (text: string) => void;
}

/**
 * Agent-only AI triage (spec 003 US2 + US6): suggested category, priority and reason,
 * a draft reply, Apply / edit, and a streamed new draft. Nothing is saved without a click.
 */
export default function AiTriagePanel({ ticket, onApplied, onUseReply }: Props) {
  const [suggestion, setSuggestion] = useState<TriageSuggestion | null>(null);
  const [category, setCategory] = useState<TicketCategory | ''>('');
  const [priority, setPriority] = useState<TicketPriority>(ticket.priority);
  const [reply, setReply] = useState('');
  const [busy, setBusy] = useState<'triage' | 'apply' | 'stream' | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [status, setStatus] = useState<string | null>(null);
  const abortRef = useRef<AbortController | null>(null);

  async function runTriage() {
    setBusy('triage');
    setError(null);
    setStatus(null);
    try {
      const result = await triageTicket(ticket.id);
      setSuggestion(result);
      if (result.source === 'ai') {
        setCategory(result.category ?? '');
        setPriority(result.priority ?? ticket.priority);
        setReply(result.reply ?? '');
      }
    } catch (err) {
      setError(errorMessage(err));
    } finally {
      setBusy(null);
    }
  }

  async function apply() {
    if (!suggestion || !category) return;
    setBusy('apply');
    setError(null);
    try {
      const updated = await updateTicket(ticket.id, {
        category,
        priority,
        triage_suggestion_id: suggestion.suggestion_id,
      });
      const changed = category !== suggestion.category || priority !== suggestion.priority;
      setStatus(changed ? 'Saved with your changes.' : 'Suggestion applied.');
      onApplied(updated);
    } catch (err) {
      setError(errorMessage(err));
    } finally {
      setBusy(null);
    }
  }

  async function writeDraft() {
    const controller = new AbortController();
    abortRef.current = controller;
    setBusy('stream');
    setError(null);
    setReply('');
    try {
      await streamReply(ticket.id, (piece) => setReply((prev) => prev + piece), controller.signal);
    } catch (err) {
      if (!controller.signal.aborted) {
        setError(
          err instanceof ApiError && err.status === 503 ? err.message : errorMessage(err),
        );
      }
    } finally {
      abortRef.current = null;
      setBusy(null);
    }
  }

  const ai = suggestion?.source === 'ai';

  return (
    <section className="ai-panel" aria-labelledby="ai-panel-heading">
      <h2 id="ai-panel-heading" className="side-heading">
        AI triage
      </h2>
      {!suggestion && (
        <p className="hint">Suggests category, priority and a first reply. You review before saving.</p>
      )}
      <button type="button" className="button-secondary" onClick={runTriage} disabled={busy !== null}>
        {busy === 'triage' ? 'Asking AI…' : suggestion ? 'Triage again' : 'Triage with AI'}
      </button>

      <div aria-live="polite" className="ai-panel-body">
        {error && <p className="field-error">{error}</p>}
        {suggestion?.source === 'fallback' && <p className="ai-fallback">{suggestion.message}</p>}
        {ai && (
          <>
            <p className="ai-reason">{suggestion.reason}</p>
            <div className="field">
              <label htmlFor="ai-category">Category</label>
              <select
                id="ai-category"
                value={category}
                onChange={(event) => setCategory(event.target.value as TicketCategory | '')}
              >
                {CATEGORIES.map((value) => (
                  <option key={value} value={value}>
                    {CATEGORY_LABELS[value]}
                  </option>
                ))}
              </select>
            </div>
            <div className="field">
              <label htmlFor="ai-priority">Priority</label>
              <select
                id="ai-priority"
                value={priority}
                onChange={(event) => setPriority(event.target.value as TicketPriority)}
              >
                {PRIORITIES.map((value) => (
                  <option key={value} value={value}>
                    {PRIORITY_LABELS[value]}
                  </option>
                ))}
              </select>
            </div>
            <button type="button" onClick={apply} disabled={busy !== null || !category}>
              {busy === 'apply' ? 'Saving…' : 'Apply to ticket'}
            </button>
            {status && <p className="ai-status">{status}</p>}
          </>
        )}

        {(ai || reply || busy === 'stream') && (
          <div className="ai-reply">
            <p className="ai-reply-label">Draft reply</p>
            <p className="ai-reply-text">
              {reply || (busy === 'stream' ? 'Writing…' : 'No draft yet.')}
            </p>
            <div className="actions">
              {busy === 'stream' ? (
                <button type="button" className="button-secondary" onClick={() => abortRef.current?.abort()}>
                  Stop
                </button>
              ) : (
                <>
                  <button
                    type="button"
                    className="button-secondary"
                    onClick={() => onUseReply(reply)}
                    disabled={!reply.trim() || busy !== null}
                  >
                    Use reply
                  </button>
                  <button type="button" className="button-quiet" onClick={writeDraft} disabled={busy !== null}>
                    Write new draft
                  </button>
                </>
              )}
            </div>
          </div>
        )}
      </div>
    </section>
  );
}
