import { api } from './client';
export const evaluationsApi = {
  list: (p?: Record<string,string>) => api('/api/v1/evaluations' + (p ? '?'+new URLSearchParams(p) : '')),
  get: (id: string) => api(`/api/v1/evaluations/${id}`),
  matrix: (id: string) => api(`/api/v1/evaluations/${id}/matrix`),
  matrixImages: (id: string, trueClass: string, predClass: string, cursor?: string) =>
    api(`/api/v1/evaluations/${id}/matrix/images?true_class_id=${trueClass}&pred_class_id=${predClass}${cursor?'&cursor='+cursor:''}`),
  bleedClasses: (id: string) => api(`/api/v1/evaluations/${id}/bleed-classes`),
};
