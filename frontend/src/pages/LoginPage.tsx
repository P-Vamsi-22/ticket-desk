import { useState, type FormEvent } from 'react';
import { login } from '../api/auth';
import { ApiError, errorMessage } from '../api/client';
import { setSession } from '../api/session';
import FormField from '../components/FormField';
import { navigate } from '../hooks/useHashRoute';
import { describedBy } from '../utils/a11y';
import SlaPicture from '../components/SlaPicture';

type Errors = Partial<Record<'email' | 'password', string>>;

export default function LoginPage() {
  const [email, setEmail] = useState('');
  const [password, setPassword] = useState('');
  const [errors, setErrors] = useState<Errors>({});
  const [formError, setFormError] = useState<string | null>(null);
  const [saving, setSaving] = useState(false);

  function validate(): Errors {
    const found: Errors = {};
    if (!/^\S+@\S+\.\S+$/.test(email.trim())) found.email = 'Enter your email address.';
    if (!password) found.password = 'Enter your password.';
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
      setSession(await login(email.trim(), password));
      navigate('/dashboard');
    } catch (err) {
      // 401 = wrong email or password (the API doesn't say which), 429 = too many attempts.
      if (err instanceof ApiError && err.status === 401) {
        setFormError('Incorrect email or password.');
      } else {
        setFormError(errorMessage(err));
      }
      setPassword('');
      setSaving(false);
    }
  }

  return (
    <>
    <section className="login-panel">
      <div className="login">
      <p className="wordmark login-wordmark">
        <svg viewBox="0 0 24 24" width="22" height="22" aria-hidden="true" focusable="false">
          <path
            fill="currentColor"
            d="M4 5h16a1 1 0 0 1 1 1v3a2.5 2.5 0 0 0 0 5v3a1 1 0 0 1-1 1H4a1 1 0 0 1-1-1v-3a2.5 2.5 0 0 0 0-5V6a1 1 0 0 1 1-1Zm11 2v2h2V7h-2Zm0 4v2h2v-2h-2Zm0 4v2h2v-2h-2Z"
          />
        </svg>
        Ticket Desk
      </p>
      <h1>Log in</h1>
      <p className="page-sub">Raise a ticket, or see what is due next.</p>
      <form className="form" onSubmit={handleSubmit} noValidate>
        <FormField id="email" label="Email" error={errors.email}>
          <input
            id="email"
            type="email"
            autoComplete="username"
            value={email}
            onChange={(event) => setEmail(event.target.value)}
            aria-invalid={errors.email ? true : undefined}
            aria-describedby={describedBy('email', errors.email)}
          />
        </FormField>
        <FormField id="password" label="Password" error={errors.password}>
          <input
            id="password"
            type="password"
            autoComplete="current-password"
            value={password}
            onChange={(event) => setPassword(event.target.value)}
            aria-invalid={errors.password ? true : undefined}
            aria-describedby={describedBy('password', errors.password)}
          />
        </FormField>
        {formError && (
          <p className="field-error" role="alert">
            {formError}
          </p>
        )}
        <button type="submit" disabled={saving}>
          {saving ? 'Logging in…' : 'Log in'}
        </button>
      </form>
      </div>
    </section>
    <SlaPicture />
    </>
  );
}
