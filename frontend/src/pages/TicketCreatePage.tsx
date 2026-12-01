import { useRef, useState, type FormEvent } from 'react';
import { errorMessage } from '../api/client';
import { createTicket } from '../api/tickets';
import { suggestTriage } from '../api/triage';
import FormField from '../components/FormField';
import { navigate } from '../hooks/useHashRoute';
import {
  CATEGORIES,
  CATEGORY_LABELS,
  PRIORITIES,
  PRIORITY_LABELS,
  type TicketCategory,
  type TicketPriority,
  type TriageSuggestion,
} from '../types/ticket';
import { describedBy } from '../utils/a11y';

type Field = 'title' | 'description';

// Policy text only; the API calculates the real due date (app/sla.py).
const SLA_HINT: Record<TicketPriority, string> = {
  HIGH: 'Due within 1 business day.',
  MEDIUM: 'Due within 3 business days.',
  LOW: 'Due within 5 business days.',
};
type Errors = Partial<Record<Field, string>>;

interface Values {
  title: string;
  description: string;
  priority: TicketPriority;
  category: TicketCategory | '';
}

function validate(values: Values): Errors {
  const errors: Errors = {};
  const title = values.title.trim();
  if (!title) errors.title = 'Title is required.';
  else if (title.length > 200) errors.title = 'Title must be 200 characters or fewer.';
  if (!values.description.trim()) errors.description = 'Description is required.';
  return errors;
}

/** "AI suggested" / "Changed from the AI suggestion (High)" under a field. */
function aiHint(suggested: string | null | undefined, current: string, label: string | undefined) {
  if (!suggested) return undefined;
  return suggested === current ? 'AI suggested' : `Changed from the AI suggestion (${label})`;
}

export default function TicketCreatePage() {
  const [values, setValues] = useState<Values>({
    title: '',
    description: '',
    priority: 'MEDIUM',
    category: '',
  });
  const [errors, setErrors] = useState<Errors>({});
  const [formError, setFormError] = useState<string | null>(null);
  const [saving, setSaving] = useState(false);
  const [suggestion, setSuggestion] = useState<TriageSuggestion | null>(null);
  const [suggesting, setSuggesting] = useState(false);
  const [suggestError, setSuggestError] = useState<string | null>(null);
  const latestRequest = useRef(0); // only the newest Suggest click counts (spec 003 edge case)

  function update<K extends keyof Values>(key: K, value: Values[K]) {
    setValues((prev) => ({ ...prev, [key]: value }));
  }

  async function handleSuggest() {
    const found = validate(values);
    setErrors(found);
    setSuggestError(null);
    if (found.title || found.description) {
      setSuggestError('Fill in the title and description first, then ask for a suggestion.');
      return;
    }
    const requestId = ++latestRequest.current;
    setSuggesting(true);
    try {
      const result = await suggestTriage(values.title.trim(), values.description.trim());
      if (requestId !== latestRequest.current) return;
      setSuggestion(result);
      if (result.source === 'ai' && result.category && result.priority) {
        setValues((prev) => ({ ...prev, category: result.category!, priority: result.priority! }));
      }
    } catch (err) {
      if (requestId === latestRequest.current) setSuggestError(errorMessage(err));
    } finally {
      if (requestId === latestRequest.current) setSuggesting(false);
    }
  }

  async function handleSubmit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    const found = validate(values);
    setErrors(found);
    setFormError(null);
    if (Object.keys(found).length > 0) return;

    setSaving(true);
    try {
      const ticket = await createTicket({
        title: values.title.trim(),
        description: values.description.trim(),
        priority: values.priority,
        category: values.category || null,
        triage_suggestion_id: suggestion?.suggestion_id,
      });
      navigate(`/tickets/${ticket.id}`);
    } catch (err) {
      setFormError(errorMessage(err));
      setSaving(false);
    }
  }

  const ai = suggestion?.source === 'ai' ? suggestion : null;
  const categoryHint = aiHint(
    ai?.category,
    values.category,
    ai?.category ? CATEGORY_LABELS[ai.category] : undefined,
  );
  const priorityAiHint = aiHint(
    ai?.priority,
    values.priority,
    ai?.priority ? PRIORITY_LABELS[ai.priority] : undefined,
  );

  return (
    <section className="page narrow">
      <div>
        <h1>New ticket</h1>
        <p className="page-sub">
          Describe the problem. AI can suggest a category and priority; you decide what is saved.
        </p>
      </div>
      <form className="form" onSubmit={handleSubmit} noValidate>
        <FormField id="title" label="Title" error={errors.title}>
          <input
            id="title"
            value={values.title}
            onChange={(event) => update('title', event.target.value)}
            aria-invalid={errors.title ? true : undefined}
            aria-describedby={describedBy('title', errors.title)}
          />
        </FormField>
        <FormField id="description" label="Description" error={errors.description}>
          <textarea
            id="description"
            rows={5}
            value={values.description}
            onChange={(event) => update('description', event.target.value)}
            aria-invalid={errors.description ? true : undefined}
            aria-describedby={describedBy('description', errors.description)}
          />
        </FormField>

        <div className="ai-suggest">
          <button
            type="button"
            className="button-secondary"
            onClick={handleSuggest}
            disabled={suggesting}
            aria-describedby="ai-suggest-note"
          >
            <svg viewBox="0 0 16 16" width="15" height="15" aria-hidden="true" focusable="false">
              <path
                fill="currentColor"
                d="M8 0l1.6 4.4L14 6l-4.4 1.6L8 12 6.4 7.6 2 6l4.4-1.6L8 0Zm5 10l.8 2.2L16 13l-2.2.8L13 16l-.8-2.2L10 13l2.2-.8L13 10Z"
              />
            </svg>
            {suggesting ? 'Suggesting…' : suggestion ? 'Suggest again' : 'Suggest category & priority'}
          </button>
          <div id="ai-suggest-note" className="ai-suggest-note" aria-live="polite">
            {suggestError && <p className="field-error">{suggestError}</p>}
            {!suggestError && ai && ai.category && ai.priority && (
              <p>
                <strong>AI suggestion:</strong> {CATEGORY_LABELS[ai.category]},{' '}
                {PRIORITY_LABELS[ai.priority].toLowerCase()} priority. {ai.reason} You can change
                either before creating the ticket.
              </p>
            )}
            {!suggestError && suggestion?.source === 'fallback' && (
              <p className="ai-fallback">{suggestion.message}</p>
            )}
            {!suggestError && !suggestion && (
              <p className="hint">Uses AI. Emails and phone numbers are hidden before sending.</p>
            )}
          </div>
        </div>

        <div className="field-row">
          <FormField id="category" label="Category" hint={categoryHint}>
            <select
              id="category"
              value={values.category}
              aria-describedby={categoryHint ? 'category-hint' : undefined}
              onChange={(event) => update('category', event.target.value as TicketCategory | '')}
            >
              <option value="">Choose a category</option>
              {CATEGORIES.map((value) => (
                <option key={value} value={value}>
                  {CATEGORY_LABELS[value]}
                </option>
              ))}
            </select>
          </FormField>
          <FormField
            id="priority"
            label="Priority"
            hint={[priorityAiHint, SLA_HINT[values.priority]].filter(Boolean).join('. ')}
          >
            <select
              id="priority"
              value={values.priority}
              aria-describedby="priority-hint"
              onChange={(event) => update('priority', event.target.value as TicketPriority)}
            >
              {PRIORITIES.map((value) => (
                <option key={value} value={value}>
                  {PRIORITY_LABELS[value]}
                </option>
              ))}
            </select>
          </FormField>
        </div>
        {formError && (
          <p className="field-error" role="alert">
            {formError}
          </p>
        )}
        <div className="actions">
          <button type="submit" disabled={saving}>
            {saving ? 'Creating…' : 'Create ticket'}
          </button>
          <a className="button-secondary" href="#/tickets">
            Cancel
          </a>
        </div>
      </form>
    </section>
  );
}
