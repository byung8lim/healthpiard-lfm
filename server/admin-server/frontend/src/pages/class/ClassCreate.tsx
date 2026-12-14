import { useState } from 'react';
import { useNavigate } from 'react-router-dom';
import { api } from '../../api/client';

export default function ClassCreate() {
  const nav = useNavigate();
  const [form, setForm] = useState({ display_name: '', code: '', description: '' });
  const [saving, setSaving] = useState(false);
  const [error, setError] = useState('');

  function set(k: string, v: string) { setForm(f => ({ ...f, [k]: v })); }

  async function handleSubmit(e: React.FormEvent) {
    e.preventDefault();
    if (!form.display_name.trim() || !form.code.trim()) { setError('클래스명과 코드는 필수입니다.'); return; }
    setSaving(true); setError('');
    try {
      await api('/api/v1/classes', { method: 'POST', body: JSON.stringify(form) });
      nav('/classes');
    } catch (e) { setError((e as Error).message); }
    finally { setSaving(false); }
  }

  return (
    <>
      <div className="page-header">
        <h1>클래스 등록</h1>
        <button className="btn-secondary" onClick={() => nav('/classes')}>← 목록</button>
      </div>
      <div className="card">
        <form onSubmit={handleSubmit}>
          <div className="form-grid">
            <div className="form-field">
              <label>클래스명 *</label>
              <input placeholder="예: 사과" value={form.display_name} onChange={e => set('display_name', e.target.value)} />
            </div>
            <div className="form-field">
              <label>코드 *</label>
              <input placeholder="예: APL-001" value={form.code} onChange={e => set('code', e.target.value)} />
            </div>
            <div className="form-field" style={{ gridColumn: '1/-1' }}>
              <label>설명</label>
              <input placeholder="클래스 설명 (선택)" value={form.description} onChange={e => set('description', e.target.value)} />
            </div>
          </div>
          {error && <p style={{ color: '#e53e3e', marginTop: 12, fontSize: 13 }}>{error}</p>}
          <div className="form-actions">
            <button className="btn-primary" type="submit" disabled={saving}>등록</button>
            <button className="btn-secondary" type="button" onClick={() => nav('/classes')}>취소</button>
          </div>
        </form>
      </div>
    </>
  );
}
