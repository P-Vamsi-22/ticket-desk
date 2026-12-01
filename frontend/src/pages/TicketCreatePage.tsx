import { useState, type FormEvent } from 'react';
import { errorMessage } from '../api/client';
import { createTicket } from '../api/tickets';
import FormField from '../components/FormField';
import { navigate } from '../hooks/useHashRoute';
import { PRIORITIES, PRIORITY_LABELS, type TicketPriority } from '../types/ticket';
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
}

function validate(values: Values): Errors {
  const errors: Errors = {};
  const title = values.title.trim();
  if (!title) errors.title = 'Title is required.';
  else if (title.length > 200) errors.title = 'Title must be 200 characters or fewer.';
  if (!values.description.trim()) errors.description = 'Description is required.';
  return errors;
}

export default function TicketCreatePage() {
  const [values, setValues] = useState<Values>({
    title: '',
    description: '',
    priority: 'MEDIUM',
  });
  const [errors, setErrors] = useState<Errors>({});
  const [formError, setFormError] = useState<string | null>(null);
  const [saving, setSaving] = useState(false);

  function update<K extends keyof Values>(key: K, value: Values[K]) {
    setValues((prev) => ({ ...prev, [key]: value }));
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
      });
      navigate(`/tickets/${ticket.id}`);
    } catch (err) {
      setFormError(errorMessage(err));
      setSaving(false);
    }
  }

  return (
    <section className="page narrow">
      <div>
        <h1>New ticket</h1>
        <p className="page-sub">Describe the problem. The due date is set from the priority when you create it.</p>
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
        <FormField id="priority" label="Priority" hint={SLA_HINT[values.priority]}>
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
