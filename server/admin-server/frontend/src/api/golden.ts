import { api } from './client';
export const goldenApi = {
  list: (p?: Record<string,string>) => api('/admin-api/golden-sets' + (p ? '?'+new URLSearchParams(p) : '')),
  get: (id: string) => api(`/admin-api/golden-sets/${id}`),
  bootstrap: (body: unknown) => api('/admin-api/golden-sets/bootstrap-from-hold-out-split', { method:'POST', body:JSON.stringify(body) }),
  create: (body: unknown) => api('/admin-api/golden-sets', { method:'POST', body:JSON.stringify(body) }),
};
