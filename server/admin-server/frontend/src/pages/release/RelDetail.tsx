import { useParams, useNavigate } from 'react-router-dom';
import { useApi } from '../../components/common/hooks';
import StatusBadge from '../../components/common/StatusBadge';
import { api } from '../../api/client';

interface RelDetail {
  release_id: string; version: string; status: string; overall_accuracy: number | null;
  class_count: number; excluded_class_count: number; created_at: string; approved_at: string | null;
  approval_note: string | null;
}

export default function RelDetail() {
  const { id } = useParams<{ id: string }>();
  const nav = useNavigate();
  const { data, error, reload } = useApi<RelDetail>(`/api/v1/releases/${id}`);

  async function handleApprove() {
    const note = prompt('승인 메모 (선택):') ?? '';
    try { await api(`/admin-api/releases/${id}/approve`, { method: 'POST', body: JSON.stringify({ note }) }); reload(); }
    catch (e) { alert((e as Error).message); }
  }
  async function handleActivate() {
    if (!confirm('이 릴리스를 활성화(배포)하시겠습니까?')) return;
    try { await api(`/admin-api/releases/${id}/activate`, { method: 'POST' }); reload(); }
    catch (e) { alert((e as Error).message); }
  }

  if (!data && !error) return <p style={{ padding: 24, color: '#64748b' }}>불러오는 중...</p>;
  if (error) return <div className="error-toast">{error}<button onClick={reload}>재시도</button></div>;

  return (
    <>
      <div className="page-header">
        <h1>릴리스 {data!.version}</h1>
        <div style={{ display: 'flex', gap: 10 }}>
          <button className="btn-secondary" onClick={() => nav('/releases')}>← 목록</button>
          {data!.status === 'pending' && <button className="btn-success" onClick={handleApprove}>승인</button>}
          {data!.status === 'approved' && <button className="btn-primary" onClick={handleActivate}>배포(활성화)</button>}
        </div>
      </div>

      <div className="detail-grid">
        {[
          ['버전', data!.version], ['상태', null],
          ['전체 정확도', data!.overall_accuracy != null ? `${(data!.overall_accuracy*100).toFixed(1)}%` : '—'],
          ['클래스 수', String(data!.class_count)], ['제외 클래스 수', String(data!.excluded_class_count)],
          ['생성일', new Date(data!.created_at).toLocaleString('ko-KR')],
          ['승인일', data!.approved_at ? new Date(data!.approved_at).toLocaleString('ko-KR') : '—'],
        ].map(([label, val]) => (
          <div key={label as string} className="detail-item">
            <div className="di-label">{label}</div>
            <div className="di-value">{label === '상태' ? <StatusBadge status={data!.status} /> : val}</div>
          </div>
        ))}
      </div>

      {data!.approval_note && (
        <div className="card" style={{ marginTop: 20 }}>
          <h2>승인 메모</h2>
          <p style={{ fontSize: 13, color: '#64748b' }}>{data!.approval_note}</p>
        </div>
      )}
    </>
  );
}
