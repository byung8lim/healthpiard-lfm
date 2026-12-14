import { useParams, useNavigate } from 'react-router-dom';
import { useApi } from '../../components/common/hooks';
import StatusBadge from '../../components/common/StatusBadge';
import { api } from '../../api/client';

interface OpsDetail { operator_id: string; name: string; email: string; role: string; status: string; created_at: string; capabilities: string[]; }

export default function OpsDetail() {
  const { id } = useParams<{ id: string }>();
  const nav = useNavigate();
  const { data, error, reload } = useApi<OpsDetail>(`/api/v1/operators/${id}`);

  async function handleDeactivate() {
    if (!confirm('이 운영자를 비활성화하시겠습니까?')) return;
    try { await api(`/api/v1/operators/${id}/deactivate`, { method: 'POST' }); reload(); }
    catch (e) { alert((e as Error).message); }
  }

  if (!data && !error) return <p style={{ padding: 24, color: '#64748b' }}>불러오는 중...</p>;
  if (error) return <div className="error-toast">{error}<button onClick={reload}>재시도</button></div>;

  return (
    <>
      <div className="page-header">
        <h1>{data!.name}</h1>
        <div style={{ display: 'flex', gap: 10 }}>
          <button className="btn-secondary" onClick={() => nav('/operators')}>← 목록</button>
          {data!.status === 'active' && <button className="btn-danger" onClick={handleDeactivate}>비활성화</button>}
        </div>
      </div>
      <div className="detail-grid">
        {[['이름', data!.name], ['이메일', data!.email], ['역할', data!.role], ['상태', null],
          ['등록일', new Date(data!.created_at).toLocaleDateString('ko-KR')]].map(([label, val]) => (
          <div key={label as string} className="detail-item">
            <div className="di-label">{label}</div>
            <div className="di-value">{label === '상태' ? <StatusBadge status={data!.status} /> : val}</div>
          </div>
        ))}
      </div>
      {data!.capabilities.length > 0 && (
        <div className="card" style={{ marginTop: 20 }}>
          <h2>보유 Capability</h2>
          <div style={{ display: 'flex', flexWrap: 'wrap', gap: 8 }}>
            {data!.capabilities.map(c => <span key={c} className="badge badge-info">{c}</span>)}
          </div>
        </div>
      )}
    </>
  );
}
