import { useState } from 'react';
import { useNavigate } from 'react-router-dom';
import { api } from '../../api/client';

interface BulkResult { approved: number; failed: number; }

export default function IsolBulk() {
  const nav = useNavigate();
  const [manifestId, setManifestId] = useState('');
  const [reason, setReason] = useState('');
  const [loading, setLoading] = useState(false);
  const [result, setResult] = useState<BulkResult | null>(null);
  const [error, setError] = useState('');

  async function handleSubmit(e: React.FormEvent) {
    e.preventDefault();
    if (!manifestId.trim()) { setError('manifest_id는 필수입니다.'); return; }
    setLoading(true); setError('');
    try {
      const r = await api<BulkResult>('/admin-api/isolation/bulk-approvals', {
        method: 'POST', body: JSON.stringify({ bulk_manifest_id: manifestId, approval_reason: reason }),
      });
      setResult(r);
    } catch (e) { setError((e as Error).message); }
    finally { setLoading(false); }
  }

  return (
    <>
      <div className="page-header">
        <h1>격리 일괄 처리</h1>
        <button className="btn-secondary" onClick={() => nav('/isolation')}>← 목록</button>
      </div>
      <div className="card">
        <p style={{ color: '#64748b', fontSize: 13, marginBottom: 20 }}>bulk_manifest 기반으로 여러 격리 이미지를 한 번에 처리합니다.</p>
        <form onSubmit={handleSubmit}>
          <div className="form-grid">
            <div className="form-field">
              <label>Bulk Manifest ID *</label>
              <input placeholder="bulk_manifest_id 입력" value={manifestId} onChange={e => setManifestId(e.target.value)} />
            </div>
            <div className="form-field">
              <label>처리 사유</label>
              <input placeholder="일괄 처리 사유 (선택)" value={reason} onChange={e => setReason(e.target.value)} />
            </div>
          </div>
          {error && <p style={{ color: '#e53e3e', marginTop: 10, fontSize: 13 }}>{error}</p>}
          <div className="form-actions">
            <button className="btn-danger" type="submit" disabled={loading}>{loading ? '처리 중...' : '일괄 승인'}</button>
            <button className="btn-secondary" type="button" onClick={() => nav('/isolation')}>취소</button>
          </div>
        </form>
        {result && (
          <div style={{ marginTop: 20, padding: 16, background: '#f0f7f4', borderRadius: 8 }}>
            <h3 style={{ color: '#2d7a4f', marginBottom: 12 }}>처리 완료</h3>
            <div className="kpi-grid" style={{ gridTemplateColumns: 'repeat(2, 1fr)' }}>
              <div className="kpi-tile"><div className="label">승인됨</div><div className="value" style={{ color: '#2d7a4f' }}>{result.approved}</div></div>
              <div className="kpi-tile"><div className="label">실패</div><div className="value" style={{ color: '#e53e3e' }}>{result.failed}</div></div>
            </div>
          </div>
        )}
      </div>
    </>
  );
}
