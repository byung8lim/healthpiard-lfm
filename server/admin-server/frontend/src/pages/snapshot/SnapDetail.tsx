import { useParams, useNavigate } from 'react-router-dom';
import { useApi } from '../../components/common/hooks';
import StatusBadge from '../../components/common/StatusBadge';

interface SnapDetail {
  snapshot_id: string; label: string; status: string; class_count: number;
  image_count: number; train_count: number; val_count: number; test_count: number;
  created_at: string;
}

export default function SnapDetail() {
  const { id } = useParams<{ id: string }>();
  const nav = useNavigate();
  const { data, error, reload } = useApi<SnapDetail>(`/api/v1/snapshots/${id}`);

  if (!data && !error) return <p style={{ padding: 24, color: '#64748b' }}>불러오는 중...</p>;
  if (error) return <div className="error-toast">{error}<button onClick={reload}>재시도</button></div>;

  const total = data!.train_count + data!.val_count + data!.test_count || 1;

  return (
    <>
      <div className="page-header">
        <h1>{data!.label}</h1>
        <div style={{ display: 'flex', gap: 10 }}>
          <button className="btn-secondary" onClick={() => nav('/snapshots')}>← 목록</button>
          <button className="btn-primary" onClick={() => nav('/training/new')}>이 스냅샷으로 학습</button>
        </div>
      </div>

      <div className="detail-grid" style={{ marginBottom: 20 }}>
        {[
          ['상태', null], ['클래스 수', String(data!.class_count)], ['전체 이미지', String(data!.image_count)],
        ].map(([label, val]) => (
          <div key={label as string} className="detail-item">
            <div className="di-label">{label}</div>
            <div className="di-value">{label === '상태' ? <StatusBadge status={data!.status} /> : val}</div>
          </div>
        ))}
      </div>

      {/* TRAIN/VAL/TEST 분포 */}
      <div className="card">
        <h2>데이터 분포 (TRAIN / VAL / TEST)</h2>
        <div className="kpi-grid" style={{ gridTemplateColumns: 'repeat(3, 1fr)' }}>
          <div className="kpi-tile">
            <div className="label">TRAIN</div>
            <div className="value">{data!.train_count}</div>
            <div className="sub">{((data!.train_count/total)*100).toFixed(1)}%</div>
          </div>
          <div className="kpi-tile">
            <div className="label">VAL</div>
            <div className="value">{data!.val_count}</div>
            <div className="sub">{((data!.val_count/total)*100).toFixed(1)}%</div>
          </div>
          <div className="kpi-tile">
            <div className="label">TEST</div>
            <div className="value">{data!.test_count}</div>
            <div className="sub">{((data!.test_count/total)*100).toFixed(1)}%</div>
          </div>
        </div>
        {/* 분포 바 */}
        <div style={{ display: 'flex', borderRadius: 6, overflow: 'hidden', height: 24, marginTop: 16 }}>
          {[
            { count: data!.train_count, color: '#2d7a4f', label: 'TRAIN' },
            { count: data!.val_count, color: '#3182ce', label: 'VAL' },
            { count: data!.test_count, color: '#d69e2e', label: 'TEST' },
          ].map(s => (
            <div key={s.label} style={{ flex: s.count, background: s.color, minWidth: s.count > 0 ? 2 : 0 }} title={`${s.label}: ${s.count}`} />
          ))}
        </div>
      </div>
    </>
  );
}
