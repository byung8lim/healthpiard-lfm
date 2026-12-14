import { useState } from 'react';
import { useNavigate } from 'react-router-dom';
import { api } from '../../api/client';

interface ImportResult { imported: number; skipped: number; failed: number; }

export default function ImageImport() {
  const nav = useNavigate();
  const [classId, setClassId] = useState('');
  const [dirPath, setDirPath] = useState('');
  const [loading, setLoading] = useState(false);
  const [result, setResult] = useState<ImportResult | null>(null);
  const [error, setError] = useState('');

  async function handleImport(e: React.FormEvent) {
    e.preventDefault();
    if (!classId.trim() || !dirPath.trim()) { setError('클래스 ID와 경로는 필수입니다.'); return; }
    setLoading(true); setError(''); setResult(null);
    try {
      const r = await api<ImportResult>('/api/v1/images/import', {
        method: 'POST', body: JSON.stringify({ class_version_id: classId, directory_path: dirPath }),
      });
      setResult(r);
    } catch (e) { setError((e as Error).message); }
    finally { setLoading(false); }
  }

  return (
    <>
      <div className="page-header">
        <h1>이미지 일괄 수집</h1>
        <button className="btn-secondary" onClick={() => nav('/images')}>← 목록</button>
      </div>
      <div className="card">
        <form onSubmit={handleImport}>
          <div className="form-grid">
            <div className="form-field">
              <label>클래스 버전 ID *</label>
              <input placeholder="class_version_id 입력" value={classId} onChange={e => setClassId(e.target.value)} />
            </div>
            <div className="form-field">
              <label>디렉토리 경로 *</label>
              <input placeholder="/storage/images/apple" value={dirPath} onChange={e => setDirPath(e.target.value)} />
            </div>
          </div>
          {error && <p style={{ color: '#e53e3e', marginTop: 10, fontSize: 13 }}>{error}</p>}
          <div className="form-actions">
            <button className="btn-primary" type="submit" disabled={loading}>
              {loading ? '수집 중...' : '수집 시작'}
            </button>
          </div>
        </form>

        {result && (
          <div style={{ marginTop: 20, padding: 16, background: '#f0f7f4', border: '1px solid #2d7a4f', borderRadius: 8 }}>
            <h3 style={{ color: '#2d7a4f', marginBottom: 12 }}>수집 완료</h3>
            <div className="kpi-grid" style={{ gridTemplateColumns: 'repeat(3, 1fr)' }}>
              <div className="kpi-tile"><div className="label">수집됨</div><div className="value" style={{ color: '#2d7a4f' }}>{result.imported}</div></div>
              <div className="kpi-tile"><div className="label">건너뜀</div><div className="value" style={{ color: '#d69e2e' }}>{result.skipped}</div></div>
              <div className="kpi-tile"><div className="label">실패</div><div className="value" style={{ color: '#e53e3e' }}>{result.failed}</div></div>
            </div>
          </div>
        )}
      </div>
    </>
  );
}
