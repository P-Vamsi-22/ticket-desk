import { useState, type FormEvent } from 'react';
import { errorMessage } from '../api/client';
import type { NewComment } from '../types/ticket';
import { describedBy } from '../utils/a11y';
import FormField from './FormField';

type Errors = Partial<Record<'body', string>>;

interface Props {
  onAdd: (data: NewComment) => Promise<void>;
  /** Text to start with, e.g. an AI draft reply (re-mount with a new key to replace it). */
  initialBody?: string;
}

export default function CommentForm({ onAdd, initialBody = '' }: Props) {
  const [body, setBody] = useState(initialBody);
  const [errors, setErrors] = useState<Errors>({});
  const [formError, setFormError] = useState<string | null>(null);
  const [saving, setSaving] = useState(false);

  function validate(): Errors {
    const found: Errors = {};
    if (!body.trim()) found.body = 'Write a comment before adding it.';
    return found;
  }

  async function handleSubmit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    const found = validate();
    setErrors(found);
    setFormError(null);
    if (Object.keys(found).length > 0) return;

    setSaving(true);
    try {
      await onAdd({ body: body.trim() });
      setBody('');
    } catch (err) {
      setFormError(errorMessage(err));
    } finally {
      setSaving(false);
    }
  }

  return (
    <form className="comment-form" onSubmit={handleSubmit} noValidate>
      <FormField id="comment-body" label="Add a comment" error={errors.body}>
        <textarea
          id="comment-body"
          rows={3}
          value={body}
          onChange={(event) => setBody(event.target.value)}
          aria-invalid={errors.body ? true : undefined}
          aria-describedby={describedBy('comment-body', errors.body)}
        />
      </FormField>
      {formError && (
        <p className="field-error" role="alert">
          {formError}
        </p>
      )}
      <button type="submit" disabled={saving}>
        {saving ? 'Adding…' : 'Add comment'}
      </button>
    </form>
  );
}
