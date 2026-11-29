import { api } from './client'; export const releaseApi = { list: () => api('/admin-api/releases') };
