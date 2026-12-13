import { api } from './client';
export const releaseApi = {
  list: (p?: Record<string,string>) => api('/admin-api/releases' + (p ? '?'+new URLSearchParams(p) : '')),
  get: (id: string) => api(`/admin-api/releases/${id}`),
  build: (body: unknown) => api('/api/v1/releases/build', { method:'POST', body:JSON.stringify(body) }),
  trainingRuns: () => api('/admin-api/training-runs?status=succeeded'),
  goldenVersions: () => api('/admin-api/golden-sets'),
};
