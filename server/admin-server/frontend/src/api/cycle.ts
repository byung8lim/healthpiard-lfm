import { api } from './client';
export const cycleApi = {
  list: (p?: Record<string,string>) => api('/admin-api/cycles' + (p ? '?'+new URLSearchParams(p) : '')),
  get: (id: string) => api(`/admin-api/cycles/${id}`),
  pause: (id: string) => api(`/admin-api/cycles/${id}/pause`, { method:'POST' }),
  resume: (id: string) => api(`/admin-api/cycles/${id}/resume`, { method:'POST' }),
  abort: (id: string) => api(`/admin-api/cycles/${id}/abort`, { method:'POST' }),
};
