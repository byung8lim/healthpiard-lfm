import { api } from './client';
export const configApi = {
  getRelease: () => api('/api/v1/config/release'),
  putRelease: (baseVersionId: string | null, values: Record<string,number>) =>
    api('/api/v1/config/release', { method:'PUT', body:JSON.stringify({ base_version_id:baseVersionId, values }) }),
  getTraining: () => api('/api/v1/config/training'),
  putTraining: (baseVersionId: string | null, values: Record<string,number>) =>
    api('/api/v1/config/training', { method:'PUT', body:JSON.stringify({ base_version_id:baseVersionId, values }) }),
  history: (namespace: string) => api(`/api/v1/config/${namespace}/history`),
};
