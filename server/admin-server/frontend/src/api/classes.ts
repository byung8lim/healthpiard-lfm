import { api } from './client';
export const classesApi = {
  list: (p?: Record<string,string>) => api('/admin-api/classes' + (p ? '?'+new URLSearchParams(p) : '')),
  get: (id: string) => api(`/admin-api/classes/${id}`),
  create: (body: unknown) => api('/admin-api/classes', { method:'POST', body:JSON.stringify(body) }),
  update: (id: string, body: unknown) => api(`/admin-api/classes/${id}`, { method:'PUT', body:JSON.stringify(body) }),
  activate: (id: string) => api(`/admin-api/classes/${id}/activate`, { method:'POST' }),
  confusion: (id: string) => api(`/admin-api/classes/${id}/confusion`),
  samples: (id: string, n = 3) => api(`/admin-api/classes/${id}/samples?n=${n}`),
};
