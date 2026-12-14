import { useParams, useNavigate } from 'react-router-dom';
import { useApi } from '../../components/common/hooks';
import StatusBadge from '../../components/common/StatusBadge';
import { api } from '../../api/client';

interface IsolDetail { isolation_id: string; class_name: string; reason: string; status: string; created_at: string; image_id: string; approved_at: string | null; }

export default function IsolDetail() {
  const { id } = useParams<{ id: string }>();
  const nav = useNavigate();
  const { data, error, reload } = useApi<IsolDetail>(`/api/v1/isolation/${id}`);

  function fmt(dt: string | null) {
    if (!dt) return '—';
    const d = new Date(dt); return `${d.getFullYear()}-${String(d.getMonth()+1).padStart(2,'0')}-${String(d.getDate()).padStart(2,'0')}`;
  }

  async function handleAction(action: 'approve' | 'restore') {
    try {
      await api(`/api/v1/isolation/${id}/${action}`, { method: 'POST' });
      reload();
    } catch (e) { alert((e as Error).message); }
  }

  if (!data && !error) return <p style={{ padding: 24, color: '#64748b' }}>불러오는 중...</p>;
  if (error) return <div className="error-toast">{error}<button onClick={reload}>재시도</button></div>;

  return (
    <>
      <div className="page-header">
        <h1>격리 이미지 상세</h1>
        <div style={{ display: 'flex', gap: 10 }}>
          <button className="btn-secondary" onClick={() => nav('/isolation')}>← 목록</button>
          {data!.status === 'pending' && <>
            <button className="btn-danger" onClick={() => handleAction('approve')}>격리 승인</button>
            <button className="btn-success" onClick={() => handleAction('restore')}>복원</button>
          </>}
        </div>
      </div>
      <div style={{ display: 'grid', gridTemplateColumns: '280px 1fr', gap: 20 }}>
        <div className="card" style={{ display: 'flex', alignItems: 'center', justifyContent: 'center', minHeight: 240 }}>
          <div style={{ width: '100%', aspectRatio: '1', background: '#e8ecf4', borderRadius: 8, display: 'flex', alignItems: 'center', justifyContent: 'center', color: '#64748b', fontSize: 13 }}>이미지 미리보기</div>
        </div>
        <div>
          <div className="detail-grid">
            {[['클래스', data!.class_name], ['격리 사유', data!.reason], ['상태', null], ['격리일', fmt(data!.created_at)], ['승인일', fmt(data!.approved_at)]].map(([label, val]) => (
              <div key={label as string} className="detail-item">
                <div className="di-label">{label}</div>
                <div className="di-value">{label === '상태' ? <StatusBadge status={data!.status} /> : val}</div>
              </div>
            ))}
          </div>
        </div>
      </div>
    </>
  );
}
