import { useState } from 'react';
import { useNavigate } from 'react-router-dom';
import { api } from '../../api/client';

export default function TrainExec() {
  const nav = useNavigate();
  const [form, setForm] = useState({ snapshot_id: '', config_version_id: '', trigger_reason: '', idempotency_key: `idem-${Date.now()}` });
  const [saving, setSaving] = useState(false);
  const [error, setError] = useState('');

  function set(k: string, v: string) { setForm(f => ({ ...f, [k]: v })); }

  async function handleSubmit(e: React.FormEvent) {
    e.preventDefault();
    if (!form.snapshot_id.trim()) { setError('스냅샷 ID는 필수입니다.'); return; }
    setSaving(true); setError('');
    try {
      const r = await api<{ run_id: string }>('/admin-api/training-runs', {
        method: 'POST',
        body: JSON.stringify({ ...form, phase_plan: 'standard', target_class_version_ids: [], seed: 42 }),
      });
      nav(`/training/${r.run_id}`);
    } catch (e) { setError((e as Error).message); }
    finally { setSaving(false); }
  }

  return (
    <>
      <div className="page-header">
        <h1>학습 실행</h1>
        <button className="btn-secondary" onClick={() => nav('/training')}>← 목록</button>
      </div>
      <div className="card">
        <form onSubmit={handleSubmit}>
          <div className="form-grid">
            <div className="form-field">
              <label>스냅샷 ID *</label>
              <input placeholder="snapshot_id 입력" value={form.snapshot_id} onChange={e => set('snapshot_id', e.target.value)} />
            </div>
            <div className="form-field">
              <label>설정 버전 ID</label>
              <input placeholder="config_version_id (선택)" value={form.config_version_id} onChange={e => set('config_version_id', e.target.value)} />
            </div>
            <div className="form-field" style={{ gridColumn: '1/-1' }}>
              <label>실행 사유</label>
              <input placeholder="학습 실행 사유 입력" value={form.trigger_reason} onChange={e => set('trigger_reason', e.target.value)} />
            </div>
          </div>
          {error && <p style={{ color: '#e53e3e', marginTop: 10, fontSize: 13 }}>{error}</p>}
          <div className="form-actions">
            <button className="btn-primary" type="submit" disabled={saving}>{saving ? '학습 요청 중...' : '학습 시작'}</button>
            <button className="btn-secondary" type="button" onClick={() => nav('/training')}>취소</button>
          </div>
        </form>
      </div>
    </>
  );
}
