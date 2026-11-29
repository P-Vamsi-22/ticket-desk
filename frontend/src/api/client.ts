import { getSession, setSession } from './session';

// Base URL from env config (.env → VITE_API_URL), never hardcoded in components.
const API_URL: string = import.meta.env.VITE_API_URL ?? 'http://localhost:8001';

export class ApiError extends Error {
  readonly status: number;
  readonly title: string;

  constructor(status: number, title: string, message: string) {
    super(message);
    this.name = 'ApiError';
    this.status = status;
    this.title = title;
  }
}

export async function request<T>(path: string, init: RequestInit = {}): Promise<T> {
  const headers = new Headers(init.headers);
  if (typeof init.body === 'string' && !headers.has('Content-Type')) {
    headers.set('Content-Type', 'application/json');
  }
  // Every call to the API carries the login token (unless the caller set its own).
  const session = getSession();
  if (session && !headers.has('Authorization')) {
    headers.set('Authorization', `Bearer ${session.token}`);
  }

  let response: Response;
  try {
    response = await fetch(`${API_URL}${path}`, { ...init, headers });
  } catch {
    throw new ApiError(0, 'Network error', 'Cannot reach the ticket API. Is the backend running?');
  }

  if (!response.ok) {
    let title = 'Error';
    let detail = `Request failed (${response.status})`;
    try {
      const body: unknown = await response.json();
      if (body && typeof body === 'object') {
        const problem = body as { title?: unknown; detail?: unknown };
        if (typeof problem.title === 'string') title = problem.title;
        if (typeof problem.detail === 'string') detail = problem.detail;
      }
    } catch {
      // no JSON body – keep the generic message
    }
    // Expired or invalid token: log out, the app then shows the login page.
    if (response.status === 401 && session) {
      setSession(null);
      detail = 'Your session has expired. Please log in again.';
    }
    throw new ApiError(response.status, title, detail);
  }

  if (response.status === 204) return undefined as T;
  return (await response.json()) as T;
}

/** Friendly text for any error thrown by request(). */
export function errorMessage(err: unknown): string {
  if (err instanceof ApiError) {
    if (err.status === 422) {
      return 'The server rejected some fields. Please check the form and try again.';
    }
    return err.message;
  }
  return err instanceof Error ? err.message : 'Something went wrong';
}
