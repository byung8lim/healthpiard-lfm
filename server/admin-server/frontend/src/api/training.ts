import { api } from './client'; export const trainingApi = { list: () => api('/admin-api/training-runs') };
