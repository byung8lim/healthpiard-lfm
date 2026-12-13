import { api } from './client';
export const operatorsApi = {
  list: () => api('/admin-api/operators'),
  get: (id: string) => api(`/admin-api/operators/${id}`),
  create: (body: unknown) => api('/admin-api/operators', { method:'POST', body:JSON.stringify(body) }),
  update: (id: string, body: unknown) => api(`/admin-api/operators/${id}`, { method:'PUT', body:JSON.stringify(body) }),
  roles: () => api('/admin-api/roles'),
  dashboard: () => api('/api/v1/dashboard/summary'),
};
