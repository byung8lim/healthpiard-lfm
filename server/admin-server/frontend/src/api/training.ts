import { api } from './client';
export const trainingApi = {
  list: (p?: Record<string,string>) => api('/admin-api/training-runs' + (p ? '?'+new URLSearchParams(p) : '')),
  get: (id: string) => api(`/admin-api/training-runs/${id}`),
  create: (body: unknown) => api('/admin-api/training-runs', { method:'POST', body:JSON.stringify(body) }),
  snapshots: (p?: Record<string,string>) => api('/api/v1/snapshots' + (p ? '?'+new URLSearchParams(p) : '')),
  configVersions: () => api('/api/v1/config/release'),
};
