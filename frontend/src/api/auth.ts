import type { CurrentUser, Session, TokenResponse } from '../types/auth';
import { request } from './client';

/** OAuth2 password login: the API expects a form with "username" (our email) and "password". */
export async function login(email: string, password: string): Promise<Session> {
  const body = new URLSearchParams({ username: email, password });
  const { access_token } = await request<TokenResponse>('/auth/token', { method: 'POST', body });
  const user = await request<CurrentUser>('/auth/me', {
    headers: { Authorization: `Bearer ${access_token}` },
  });
  return { token: access_token, user };
}
