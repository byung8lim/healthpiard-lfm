import { useApi, useInterval } from '../components/common/hooks';
import StatusBadge from '../components/common/StatusBadge';
import { useNavigate } from 'react-router-dom';

interface Summary {
  active_class_count: number;
  latest_model_accuracy: number | null;
  latest_release_version: string | null;
  latest_release_status: string | null;
  pipeline_steps: { step: string; status: string; started_at: string | null }[];
  recent_events: { occurred_at: string; message: string }[];
}

const STEP_LABEL: Record<string, string> = {
  image_loading: '이미지 로딩', snapshot: '스냅샷 생성', training: '학습 실행',
  evaluation: '평가', release: '릴리스',
};

export default function Dashboard() {
  const { data, error, reload } = useApi<Summary>('/api/v1/dashboard/summary');
  const nav = useNavigate();
  useInterval(reload, 30000);

  function fmt(dt: string | null) {
    if (!dt) return '—';
    const d = new Date(dt);
    return `${String(d.getMonth()+1).padStart(2,'0')}-${String(d.getDate()).padStart(2,'0')} ${String(d.getHours()).padStart(2,'0')}:${String(d.getMinutes()).padStart(2,'0')}`;
  }

  return (
    <>
      {error && (
        <div className="error-toast">
          현황을 불러오지 못했습니다.
          <button onClick={reload}>재시도</button>
        </div>
      )}

      {/* KPI 타일 */}
      <div className="kpi-grid">
        <div className="kpi-tile">
          <div className="label">활성 클래스</div>
          <div className="value">{data?.active_class_count ?? '—'} 개</div>
        </div>
        <div className="kpi-tile">
          <div className="label">최신 모델 정확도</div>
          <div className="value">
            {data?.latest_model_accuracy != null ? `${(data.latest_model_accuracy * 100).toFixed(1)}%` : '—'}
          </div>
        </div>
        <div className="kpi-tile">
          <div className="label">릴리스 상태</div>
          <div className="value" style={{ fontSize: 18 }}>
            {data?.latest_release_version ?? '—'}
          </div>
          {data?.latest_release_status && (
            <div className="sub"><StatusBadge status={data.latest_release_status} /></div>
          )}
        </div>
      </div>

      {/* 파이프라인 현황 */}
      <div className="card">
        <h2>학습 파이프라인 현황</h2>
        <div className="tbl-wrap">
          <table className="step-table">
            <thead><tr><th>단계</th><th>상태</th><th>시작</th></tr></thead>
            <tbody>
              {(data?.pipeline_steps ?? []).map((s, i) => (
                <tr key={i}>
                  <td>{STEP_LABEL[s.step] ?? s.step}</td>
                  <td><StatusBadge status={s.status} /></td>
                  <td>{fmt(s.started_at)}</td>
                </tr>
              ))}
              {!data && <tr><td colSpan={3} style={{ textAlign: 'center', color: '#64748b', padding: 20 }}>데이터가 없습니다.</td></tr>}
            </tbody>
          </table>
        </div>
      </div>

      {/* 최근 이벤트 */}
      <div className="card">
        <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: 14 }}>
          <h2 style={{ marginBottom: 0 }}>최근 이벤트</h2>
          <button className="btn-secondary" style={{ fontSize: 12 }} onClick={() => nav('/cycles')}>전체 보기 →</button>
        </div>
        <div className="timeline">
          {(data?.recent_events ?? []).slice(0, 10).map((e, i) => (
            <div key={i} className="timeline-item">
              <span className="ts">{fmt(e.occurred_at)}</span>
              <span className="msg">{e.message}</span>
            </div>
          ))}
          {!data?.recent_events?.length && <p className="empty-state">데이터가 없습니다.</p>}
        </div>
      </div>
    </>
  );
}
