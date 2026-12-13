import { api } from './client';
import { session } from '../store/session';
const base = import.meta.env.VITE_API_BASE_URL ?? '';
export const isolationApi = {
  list: (p?: Record<string,string>) => api('/admin-api/isolation' + (p ? '?'+new URLSearchParams(p) : '')),
  get: (id: string) => api(`/admin-api/isolation/${id}`),
  approve: (body: unknown) => api('/admin-api/isolation/bulk-approvals', { method:'POST', body:JSON.stringify(body) }),
  bulkUpload: async (file: File) => {
    const fd = new FormData(); fd.append('file', file);
    const headers = new Headers();
    const token = session.getToken();
    if (token) headers.set('Authorization', `Bearer ${token}`);
    const r = await fetch(`${base}/admin-api/isolation/bulk`, { method:'POST', headers, body:fd });
    if (!r.ok) throw new Error(`API 오류 (${r.status})`);
    return r.json();
  },
};
