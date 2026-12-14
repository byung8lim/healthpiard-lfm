import { useState } from 'react';
import { useNavigate } from 'react-router-dom';
import { api } from '../../api/client';

export default function SnapCreate() {
  const nav = useNavigate();
  const [form, setForm] = useState({ label: '', description: '', train_ratio: 0.7, val_ratio: 0.15, test_ratio: 0.15 });
  const [saving, setSaving] = useState(false);
  const [error, setError] = useState('');

  function set(k: string, v: string | number) { setForm(f => ({ ...f, [k]: v })); }

  async function handleSubmit(e: React.FormEvent) {
    e.preventDefault();
    const sum = form.train_ratio + form.val_ratio + form.test_ratio;
    if (Math.abs(sum - 1) > 0.01) { setError('TRAIN + VAL + TEST 비율 합계는 1.0이어야 합니다.'); return; }
    setSaving(true); setError('');
    try {
      const r = await api<{ snapshot_id: string }>('/api/v1/snapshots', { method: 'POST', body: JSON.stringify(form) });
      nav(`/snapshots/${r.snapshot_id}`);
    } catch (e) { setError((e as Error).message); }
    finally { setSaving(false); }
  }

  return (
    <>
      <div className="page-header">
        <h1>스냅샷 생성</h1>
        <button className="btn-secondary" onClick={() => nav('/snapshots')}>← 목록</button>
      </div>
      <div className="card">
        <form onSubmit={handleSubmit}>
          <div className="form-grid">
            <div className="form-field">
              <label>스냅샷명 *</label>
              <input placeholder="예: SS-032" value={form.label} onChange={e => set('label', e.target.value)} required />
            </div>
            <div className="form-field">
              <label>설명</label>
              <input placeholder="스냅샷 설명 (선택)" value={form.description} onChange={e => set('description', e.target.value)} />
            </div>
            <div className="form-field">
              <label>TRAIN 비율</label>
              <input type="number" min={0} max={1} step={0.05} value={form.train_ratio} onChange={e => set('train_ratio', Number(e.target.value))} />
            </div>
            <div className="form-field">
              <label>VAL 비율</label>
              <input type="number" min={0} max={1} step={0.05} value={form.val_ratio} onChange={e => set('val_ratio', Number(e.target.value))} />
            </div>
            <div className="form-field">
              <label>TEST 비율</label>
              <input type="number" min={0} max={1} step={0.05} value={form.test_ratio} onChange={e => set('test_ratio', Number(e.target.value))} />
            </div>
          </div>
          {error && <p style={{ color: '#e53e3e', marginTop: 10, fontSize: 13 }}>{error}</p>}
          <div className="form-actions">
            <button className="btn-primary" type="submit" disabled={saving}>생성</button>
            <button className="btn-secondary" type="button" onClick={() => nav('/snapshots')}>취소</button>
          </div>
        </form>
      </div>
    </>
  );
}
