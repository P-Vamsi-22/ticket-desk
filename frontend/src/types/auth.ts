export type UserRole = 'EMPLOYEE' | 'AGENT';

export const ROLE_LABELS: Record<UserRole, string> = {
  EMPLOYEE: 'Employee',
  AGENT: 'Agent',
};

export interface CurrentUser {
  id: number;
  name: string;
  email: string;
  role: UserRole;
}

export interface TokenResponse {
  access_token: string;
  token_type: string;
}

export interface Session {
  token: string;
  user: CurrentUser;
}
