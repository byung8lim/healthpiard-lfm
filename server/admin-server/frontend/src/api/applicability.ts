import { api } from './client'; export const applicabilityApi = { get: (releaseId: string) => api(`/api/v1/releases/${releaseId}/applicability`) };
