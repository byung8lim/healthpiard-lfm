import { beforeEach, describe, expect, it, vi } from 'vitest';
import { api } from './client';
import { session } from '../store/session';
describe('API client',()=>{beforeEach(()=>{sessionStorage.clear();vi.stubGlobal('fetch',vi.fn(async (_url,init)=>({ok:true,status:200,json:async()=>({headers:(init as RequestInit).headers})} as Response)));});it('automatically injects bearer token',async()=>{session.setToken('sample');const result=await api<{headers:Headers}>('/health');expect(new Headers(result.headers).get('Authorization')).toBe('Bearer sample');});});
