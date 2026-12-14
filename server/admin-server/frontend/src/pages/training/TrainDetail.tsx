import { useParams, useNavigate } from 'react-router-dom';
import { useApi, useInterval } from '../../components/common/hooks';
import StatusBadge from '../../components/common/StatusBadge';

interface TrainDetail {
  run_id: string; snapshot_label: string; status: string;
  accuracy: number | null; epoch_current: number | null; epoch_total: number | null;
  started_at: string | null; finished_at: string | null; failure_reason: string | null;
  logs: string[];
}

export default function TrainDetail() {
  const { id } = useParams<{ id: string }>();
  const nav = useNavigate();
  const { data, error, reload } = useApi<TrainDetail>(`/api/v1/training/${id}`);

  // 실행 중이면 10초마다 갱신
  useInterval(() => { if (data?.status === 'running') reload(); }, 10000);

  function fmt(dt: string | null) {
    if (!dt) return '—';
    const d = new Date(dt); return `${d.getFullYear()}-${String(d.getMonth()+1).padStart(2,'0')}-${String(d.getDate()).padStart(2,'0')} ${String(d.getHours()).padStart(2,'0')}:${String(d.getMinutes()).padStart(2,'0')}`;
  }

  if (!data && !error) return <p style={{ padding: 24, color: '#64748b' }}>불러오는 중...</p>;
  if (error) return <div className="error-toast">{error}<button onClick={reload}>재시도</button></div>;

  const progress = data!.epoch_total ? Math.round((data!.epoch_current ?? 0) / data!.epoch_total * 100) : null;

  return (
    <>
      <div className="page-header">
        <h1>학습 상세</h1>
        <button className="btn-secondary" onClick={() => nav('/training')}>← 목록</button>
      </div>

      <div className="detail-grid" style={{ marginBottom: 20 }}>
        {[
          ['스냅샷', data!.snapshot_label], ['상태', null],
          ['정확도', data!.accuracy != null ? `${(data!.accuracy*100).toFixed(1)}%` : '—'],
          ['시작일', fmt(data!.started_at)], ['완료일', fmt(data!.finished_at)],
        ].map(([label, val]) => (
          <div key={label as string} className="detail-item">
            <div className="di-label">{label}</div>
            <div className="di-value">{label === '상태' ? <StatusBadge status={data!.status} /> : val}</div>
          </div>
        ))}
      </div>

      {/* 진행률 */}
      {data!.status === 'running' && progress !== null && (
        <div className="card">
          <h2>학습 진행률</h2>
          <p style={{ fontSize: 13, color: '#64748b', marginBottom: 8 }}>
            Epoch {data!.epoch_current ?? 0} / {data!.epoch_total} ({progress}%)
          </p>
          <div style={{ background: '#e8ecf4', borderRadius: 6, height: 16, overflow: 'hidden' }}>
            <div style={{ width: `${progress}%`, background: '#3182ce', height: '100%', transition: 'width .5s' }} />
          </div>
        </div>
      )}

      {/* 실패 로그 */}
      {data!.failure_reason && (
        <div className="card">
          <h2 style={{ color: '#e53e3e' }}>실패 사유</h2>
          <pre style={{ background: '#fff0f0', padding: 12, borderRadius: 6, fontSize: 12, whiteSpace: 'pre-wrap' }}>{data!.failure_reason}</pre>
        </div>
      )}

      {/* 로그 */}
      {data!.logs?.length > 0 && (
        <div className="card">
          <h2>학습 로그</h2>
          <pre style={{ background: '#f4f6fa', padding: 12, borderRadius: 6, fontSize: 11, maxHeight: 300, overflow: 'auto', whiteSpace: 'pre-wrap' }}>
            {data!.logs.join('\n')}
          </pre>
        </div>
      )}
    </>
  );
}
