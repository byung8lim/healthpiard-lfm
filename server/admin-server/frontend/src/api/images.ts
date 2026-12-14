import { api } from './client';
import { session } from '../store/session';
const base = import.meta.env.VITE_API_BASE_URL ?? '';
export const imagesApi = {
  list: (p?: Record<string,string>) => api('/admin-api/images' + (p ? '?'+new URLSearchParams(p) : '')),
  get: (id: string) => api(`/admin-api/images/${id}`),
  import: async (classVersionId: string, files: File[]) => {
    const fd = new FormData();
    fd.append('class_version_id', classVersionId);
    files.forEach(f => fd.append('files', f));
    const headers = new Headers();
    const token = session.getToken();
    if (token) headers.set('Authorization', `Bearer ${token}`);
    const r = await fetch(`${base}/admin-api/images/import`, { method:'POST', headers, body:fd });
    if (!r.ok) throw new Error(`API 오류 (${r.status})`);
    return r.json();
  },
  qualityList: (p?: Record<string,string>) => api('/admin-api/images/quality' + (p ? '?'+new URLSearchParams(p) : '')),
  predictions: (id: string) => api(`/admin-api/images/${id}/predictions`).catch(() => ({ items: [] })),
  isolate: (id: string) => api(`/admin-api/images/${id}/isolate`, { method:'POST' }),
  approve: (id: string) => api(`/admin-api/images/${id}/approve`, { method:'POST' }),
  getFileBlobUrl: async (id: string): Promise<string> => {
    const headers = new Headers();
    const token = session.getToken();
    if (token) headers.set('Authorization', `Bearer ${token}`);
    const r = await fetch(`${base}/admin-api/images/${id}/file`, { headers });
    if (!r.ok) throw new Error(`이미지 로드 실패 (${r.status})`);
    const blob = await r.blob();
    return URL.createObjectURL(blob);
  },
};

