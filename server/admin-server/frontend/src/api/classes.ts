import { api } from './client';
export const classesApi = {
  list: (p?: Record<string,string>) => api('/admin-api/classes' + (p ? '?'+new URLSearchParams(p) : '')),
  get: (id: string) => api(`/admin-api/classes/${id}`),
  create: (body: unknown) => api('/admin-api/classes', { method:'POST', body:JSON.stringify(body) }),
  update: (id: string, body: unknown) => api(`/admin-api/classes/${id}`, { method:'PUT', body:JSON.stringify(body) }),
};
