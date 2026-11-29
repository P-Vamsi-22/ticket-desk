import { useState, type FormEvent } from 'react';
import { errorMessage } from '../api/client';
import { createTicket } from '../api/tickets';
import FormField from '../components/FormField';
import { navigate } from '../hooks/useHashRoute';
import { PRIORITIES, PRIORITY_LABELS, type TicketPriority } from '../types/ticket';
import { describedBy } from '../utils/a11y';

type Field = 'title' | 'description';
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
    <section className="narrow">
      <h1>New ticket</h1>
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
        <FormField id="priority" label="Priority">
          <select
            id="priority"
            value={values.priority}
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
