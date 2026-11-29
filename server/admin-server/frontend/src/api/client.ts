import { session } from '../store/session';
const base = import.meta.env.VITE_API_BASE_URL ?? '';
export async function api<T>(path: string, init: RequestInit = {}): Promise<T> {
  const headers = new Headers(init.headers); const token = session.getToken();
  if (token) headers.set('Authorization', `Bearer ${token}`);
  if (init.body && !headers.has('Content-Type')) headers.set('Content-Type', 'application/json');
  const response = await fetch(`${base}${path}`, { ...init, headers });
  if (!response.ok) throw new Error(`API 요청 실패 (${response.status})`);
  return response.status === 204 ? undefined as T : response.json();
}
