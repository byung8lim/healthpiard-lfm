import '@testing-library/jest-dom';
import { vi } from 'vitest';

// fetch mock — 기본값: 빈 목록 응답
vi.stubGlobal('fetch', vi.fn(async () => ({
  ok: true,
  status: 200,
  json: async () => ({ items: [], total: 0 }),
} as unknown as Response)));
