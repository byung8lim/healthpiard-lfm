import { useState } from 'react';
import { useNavigate } from 'react-router-dom';
import { api } from '../../api/client';

export default function OpsCreate() {
  const nav = useNavigate();
  const [form, setForm] = useState({ name: '', email: '', role_id: '' });
  const [saving, setSaving] = useState(false);
  const [error, setError] = useState('');

  async function handleSubmit(e: React.FormEvent) {
    e.preventDefault();
    if (!form.name.trim() || !form.email.trim()) { setError('이름과 이메일은 필수입니다.'); return; }
    setSaving(true); setError('');
    try {
      await api('/api/v1/operators', { method: 'POST', body: JSON.stringify(form) });
      nav('/operators');
    } catch (e) { setError((e as Error).message); }
    finally { setSaving(false); }
  }

  return (
    <>
      <div className="page-header">
        <h1>운영자 등록</h1>
        <button className="btn-secondary" onClick={() => nav('/operators')}>← 목록</button>
      </div>
      <div className="card">
        <form onSubmit={handleSubmit}>
          <div className="form-grid">
            <div className="form-field">
              <label>이름 *</label>
              <input placeholder="운영자 이름" value={form.name} onChange={e => setForm(f => ({...f, name: e.target.value}))} />
            </div>
            <div className="form-field">
              <label>이메일 *</label>
              <input type="email" placeholder="이메일 주소" value={form.email} onChange={e => setForm(f => ({...f, email: e.target.value}))} />
            </div>
            <div className="form-field">
              <label>역할 ID</label>
              <input placeholder="role_id (선택)" value={form.role_id} onChange={e => setForm(f => ({...f, role_id: e.target.value}))} />
            </div>
          </div>
          {error && <p style={{ color: '#e53e3e', marginTop: 10, fontSize: 13 }}>{error}</p>}
          <div className="form-actions">
            <button className="btn-primary" type="submit" disabled={saving}>등록</button>
            <button className="btn-secondary" type="button" onClick={() => nav('/operators')}>취소</button>
          </div>
        </form>
      </div>
    </>
  );
}
