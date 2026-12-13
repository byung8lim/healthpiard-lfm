import { api } from './client';
export const feedbackApi = {
  list: (p?: Record<string,string>) => api('/admin-api/field-feedback' + (p ? '?'+new URLSearchParams(p) : '')),
  get: (id: string) => api(`/admin-api/field-feedback/${id}`),
  forVerification: (id: string) => api(`/admin-api/field-feedback/${id}/for-verification`),
  submit: (id: string, body: unknown) => api(`/admin-api/field-feedback/${id}/blind-verifications`, { method:'POST', body:JSON.stringify(body) }),
  impact: (p?: Record<string,string>) => api('/admin-api/impact-reports' + (p ? '?'+new URLSearchParams(p) : '')),
};
