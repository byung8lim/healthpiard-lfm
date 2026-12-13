import { api } from './client';
export const snapshotsApi = {
  list: (p?: Record<string,string>) => api('/api/v1/snapshots' + (p ? '?'+new URLSearchParams(p) : '')),
  get: (id: string) => api(`/api/v1/snapshots/${id}`),
  create: (body: unknown) => api('/api/v1/snapshots', { method:'POST', body:JSON.stringify(body) }),
};
