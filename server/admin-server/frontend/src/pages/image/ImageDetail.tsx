import { useParams, useNavigate } from 'react-router-dom';
import { useApi } from '../../components/common/hooks';
import StatusBadge from '../../components/common/StatusBadge';
import { api } from '../../api/client';

interface ImageDetail {
  image_id: string; class_name: string; status: string;
  byte_hash: string; file_path: string; width: number; height: number;
  created_at: string; isolation_reason: string | null;
}

export default function ImageDetail() {
  const { id } = useParams<{ id: string }>();
  const nav = useNavigate();
  const { data, error, reload } = useApi<ImageDetail>(`/api/v1/images/${id}`);

  function fmt(dt: string) {
    const d = new Date(dt);
    return `${d.getFullYear()}-${String(d.getMonth()+1).padStart(2,'0')}-${String(d.getDate()).padStart(2,'0')} ${String(d.getHours()).padStart(2,'0')}:${String(d.getMinutes()).padStart(2,'0')}`;
  }

  async function handleIsolate() {
    if (!confirm('이 이미지를 격리하시겠습니까?')) return;
    try {
      await api(`/api/v1/images/${id}/isolate`, { method: 'POST', body: JSON.stringify({ reason: '수동 격리' }) });
      reload();
    } catch (e) { alert((e as Error).message); }
  }

  if (!data && !error) return <p style={{ padding: 24, color: '#64748b' }}>불러오는 중...</p>;
  if (error) return <div className="error-toast">{error}<button onClick={reload}>재시도</button></div>;

  return (
    <>
      <div className="page-header">
        <h1>이미지 상세</h1>
        <div style={{ display: 'flex', gap: 10 }}>
          <button className="btn-secondary" onClick={() => nav('/images')}>← 목록</button>
          {data!.status !== 'isolated' && (
            <button className="btn-danger" onClick={handleIsolate}>격리</button>
          )}
        </div>
      </div>

      <div style={{ display: 'grid', gridTemplateColumns: '300px 1fr', gap: 20 }}>
        {/* 좌측: 이미지 미리보기 */}
        <div className="card" style={{ display: 'flex', flexDirection: 'column', alignItems: 'center', justifyContent: 'center', minHeight: 280 }}>
          <div style={{ width: '100%', aspectRatio: '1', background: '#e8ecf4', borderRadius: 8, display: 'flex', alignItems: 'center', justifyContent: 'center', color: '#64748b', fontSize: 13 }}>
            이미지 미리보기
          </div>
          <p style={{ fontSize: 11, color: '#64748b', marginTop: 8 }}>{data!.width} × {data!.height}</p>
        </div>

        {/* 우측: 메타 정보 */}
        <div>
          <div className="detail-grid">
            {[
              ['클래스', data!.class_name],
              ['상태', null],
              ['등록일', fmt(data!.created_at)],
              ['격리 사유', data!.isolation_reason ?? '—'],
            ].map(([label, val]) => (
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
