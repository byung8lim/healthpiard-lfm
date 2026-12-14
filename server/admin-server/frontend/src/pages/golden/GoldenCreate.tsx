import { useState } from 'react';
import { useNavigate } from 'react-router-dom';
import { api } from '../../api/client';

export default function GoldenCreate() {
  const nav = useNavigate();
  const [form, setForm] = useState({ label: '', description: '', split_ratio: 0.1 });
  const [saving, setSaving] = useState(false);
  const [error, setError] = useState('');

  async function handleSubmit(e: React.FormEvent) {
    e.preventDefault();
    if (!form.label.trim()) { setError('골든셋명은 필수입니다.'); return; }
    setSaving(true); setError('');
    try {
      await api('/admin-api/golden-sets/versions', { method: 'POST', body: JSON.stringify(form) });
      nav('/golden');
    } catch (e) { setError((e as Error).message); }
    finally { setSaving(false); }
  }

  return (
    <>
      <div className="page-header">
        <h1>골든셋 생성</h1>
        <button className="btn-secondary" onClick={() => nav('/golden')}>← 목록</button>
      </div>
      <div className="card">
        <form onSubmit={handleSubmit}>
          <div className="form-grid">
            <div className="form-field">
              <label>골든셋명 *</label>
              <input placeholder="예: GS-2026-12" value={form.label} onChange={e => setForm(f => ({...f, label: e.target.value}))} />
            </div>
            <div className="form-field">
              <label>Hold-out 분할 비율</label>
              <input type="number" min={0.05} max={0.3} step={0.05} value={form.split_ratio} onChange={e => setForm(f => ({...f, split_ratio: Number(e.target.value)}))} />
            </div>
            <div className="form-field" style={{ gridColumn: '1/-1' }}>
              <label>설명</label>
              <input placeholder="골든셋 설명 (선택)" value={form.description} onChange={e => setForm(f => ({...f, description: e.target.value}))} />
            </div>
          </div>
          {error && <p style={{ color: '#e53e3e', marginTop: 10, fontSize: 13 }}>{error}</p>}
          <div className="form-actions">
            <button className="btn-primary" type="submit" disabled={saving}>생성</button>
            <button className="btn-secondary" type="button" onClick={() => nav('/golden')}>취소</button>
          </div>
        </form>
      </div>
    </>
  );
}
