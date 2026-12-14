import { useParams, useNavigate } from 'react-router-dom';
import { useApi } from '../../components/common/hooks';
import StatusBadge from '../../components/common/StatusBadge';
import { api } from '../../api/client';

interface CycleDetail { cycle_id: string; label: string; status: string; iteration: number; started_at: string; runs: { run_id: string; status: string; accuracy: number | null; started_at: string }[]; }

export default function CycleDetail() {
  const { id } = useParams<{ id: string }>();
  const nav = useNavigate();
  const { data, error, reload } = useApi<CycleDetail>(`/api/v1/cycles/${id}`);

  async function control(action: 'pause' | 'resume' | 'abort') {
    try { await api(`/admin-api/cycles/${id}/${action}`, { method: 'POST' }); reload(); }
    catch (e) { alert((e as Error).message); }
  }

  if (!data && !error) return <p style={{ padding: 24, color: '#64748b' }}>불러오는 중...</p>;
  if (error) return <div className="error-toast">{error}<button onClick={reload}>재시도</button></div>;

  return (
    <>
      <div className="page-header">
        <h1>{data!.label}</h1>
        <div style={{ display: 'flex', gap: 10 }}>
          <button className="btn-secondary" onClick={() => nav('/cycles')}>← 목록</button>
          {data!.status === 'running' && <button className="btn-secondary" onClick={() => control('pause')}>일시정지</button>}
          {data!.status === 'paused' && <button className="btn-success" onClick={() => control('resume')}>재개</button>}
          {['running','paused'].includes(data!.status) && <button className="btn-danger" onClick={() => control('abort')}>중단</button>}
        </div>
      </div>

      <div className="detail-grid" style={{ marginBottom: 20 }}>
        {[['상태', null], ['반복 횟수', String(data!.iteration)], ['시작일', new Date(data!.started_at).toLocaleString('ko-KR')]].map(([label, val]) => (
          <div key={label as string} className="detail-item">
            <div className="di-label">{label}</div>
            <div className="di-value">{label === '상태' ? <StatusBadge status={data!.status} /> : val}</div>
          </div>
        ))}
      </div>

      <div className="card">
        <h2>학습 실행 이력</h2>
        <div className="tbl-wrap">
          <table>
            <thead><tr><th>학습 ID</th><th>상태</th><th>정확도</th><th>시작일</th></tr></thead>
            <tbody>
              {data!.runs.map(r => (
                <tr key={r.run_id} onClick={() => nav(`/training/${r.run_id}`)}>
                  <td style={{ fontFamily: 'monospace' }}>{r.run_id.slice(0,8)}…</td>
                  <td><StatusBadge status={r.status} /></td>
                  <td>{r.accuracy != null ? `${(r.accuracy*100).toFixed(1)}%` : '—'}</td>
                  <td>{new Date(r.started_at).toLocaleString('ko-KR')}</td>
                </tr>
              ))}
              {!data!.runs.length && <tr><td colSpan={4} className="empty-state">데이터가 없습니다.</td></tr>}
            </tbody>
          </table>
        </div>
      </div>
    </>
  );
}
