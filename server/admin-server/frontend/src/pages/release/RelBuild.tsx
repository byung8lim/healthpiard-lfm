import { useState } from 'react';
import { useNavigate } from 'react-router-dom';
import { api } from '../../api/client';

interface GateResult { gate: string; passed: boolean; value: number | null; threshold: number | null; detail: string; }
interface BuildResult { release_id: string; gates: GateResult[]; overall_passed: boolean; }

export default function RelBuild() {
  const nav = useNavigate();
  const [runId, setRunId] = useState('');
  const [loading, setLoading] = useState(false);
  const [result, setResult] = useState<BuildResult | null>(null);
  const [error, setError] = useState('');

  const GATE_LABEL: Record<string, string> = {
    class_accuracy: '클래스별 정확도', quantization_drop: '양자화 정밀도 하락',
    min_class_count: '최소 클래스 수', bleed_class_check: '블리클래스 검사',
  };

  async function handleBuild(e: React.FormEvent) {
    e.preventDefault();
    if (!runId.trim()) { setError('학습 실행 ID는 필수입니다.'); return; }
    setLoading(true); setError('');
    try {
      const r = await api<BuildResult>('/admin-api/releases', {
        method: 'POST', body: JSON.stringify({ training_run_id: runId }),
      });
      setResult(r);
    } catch (e) { setError((e as Error).message); }
    finally { setLoading(false); }
  }

  return (
    <>
      <div className="page-header">
        <h1>릴리스 빌드</h1>
        <button className="btn-secondary" onClick={() => nav('/releases')}>← 목록</button>
      </div>
      <div className="card">
        <form onSubmit={handleBuild}>
          <div className="form-grid">
            <div className="form-field">
              <label>학습 실행 ID *</label>
              <input placeholder="training_run_id 입력" value={runId} onChange={e => setRunId(e.target.value)} />
            </div>
          </div>
          {error && <p style={{ color: '#e53e3e', marginTop: 10, fontSize: 13 }}>{error}</p>}
          <div className="form-actions">
            <button className="btn-primary" type="submit" disabled={loading}>{loading ? '빌드 중...' : '릴리스 빌드 시작'}</button>
          </div>
        </form>
      </div>

      {result && (
        <div className="card">
          <h2 style={{ color: result.overall_passed ? '#2d7a4f' : '#e53e3e' }}>
            {result.overall_passed ? '✓ 품질 Gate 통과' : '✗ 품질 Gate 실패'}
          </h2>
          <div className="tbl-wrap" style={{ marginTop: 16 }}>
            <table>
              <thead><tr><th>Gate 항목</th><th>기준값</th><th>실측값</th><th>결과</th><th>상세</th></tr></thead>
              <tbody>
                {result.gates.map(g => (
                  <tr key={g.gate}>
                    <td>{GATE_LABEL[g.gate] ?? g.gate}</td>
                    <td>{g.threshold != null ? g.threshold : '—'}</td>
                    <td>{g.value != null ? (g.value < 2 ? `${(g.value*100).toFixed(1)}%` : g.value) : '—'}</td>
                    <td><span className={`badge ${g.passed ? 'badge-ok' : 'badge-err'}`}>{g.passed ? '통과' : '실패'}</span></td>
                    <td style={{ fontSize: 12, color: '#64748b' }}>{g.detail}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
          {result.overall_passed && (
            <div className="form-actions">
              <button className="btn-success" onClick={() => nav(`/releases/${result.release_id}`)}>릴리스 상세 보기 →</button>
            </div>
          )}
        </div>
      )}
    </>
  );
}
