import { useState, type FormEvent } from 'react';
import { ApiError, errorMessage } from '../api/client';
import { NEXT_STATUSES, STATUSES, STATUS_LABELS, type TicketStatus } from '../types/ticket';

interface StatusChangerProps {
  current: TicketStatus;
  onChange: (next: TicketStatus) => Promise<void>;
}

/** Parent re-mounts this with key={status}, so the form resets after each change. */
export default function StatusChanger({ current, onChange }: StatusChangerProps) {
  const options = STATUSES.filter((status) => status !== current);
  const allowed = NEXT_STATUSES[current];
  const [next, setNext] = useState<TicketStatus>(allowed[0] ?? options[0]);
  const [error, setError] = useState<string | null>(null);
  const [saving, setSaving] = useState(false);

  async function handleSubmit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    setError(null);
    setSaving(true);
    try {
      await onChange(next);
    } catch (err) {
      if (err instanceof ApiError && err.status === 409) {
        setError(
          `${STATUS_LABELS[current]} tickets can't move to ${STATUS_LABELS[next]}. Pick one of the allowed statuses.`,
        );
      } else {
        setError(errorMessage(err));
      }
      setSaving(false);
    }
  }

  const hint = allowed.length
    ? `Can move to ${allowed.map((status) => STATUS_LABELS[status]).join(' or ')}`
    : 'Closed tickets cannot change status.';

  return (
    <form className="status-changer" onSubmit={handleSubmit} noValidate>
      <h2 className="side-heading">Change status</h2>
      <div className="field">
        <label htmlFor="next-status">Move to</label>
        <select
          id="next-status"
          value={next}
          aria-describedby="next-status-hint"
          onChange={(event) => setNext(event.target.value as TicketStatus)}
        >
          {options.map((status) => (
            <option key={status} value={status}>
              {STATUS_LABELS[status]}
            </option>
          ))}
        </select>
        <p id="next-status-hint" className="hint">
          {hint}
        </p>
      </div>
      <button type="submit" disabled={saving}>
        {saving ? 'Saving…' : 'Update status'}
      </button>
      {error && (
        <p className="field-error" role="alert">
          {error}
        </p>
      )}
    </form>
  );
}
