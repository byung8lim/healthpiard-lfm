import { useState } from 'react';
import { useNavigate } from 'react-router-dom';
import { useApi, useDebounce } from '../../components/common/hooks';
import Pagination from '../../components/common/Pagination';
import StatusBadge from '../../components/common/StatusBadge';

interface ImgItem { image_id: string; class_name: string; status: string; byte_hash: string; created_at: string; }
interface ImgPage { items: ImgItem[]; total: number; }

export default function ImageList() {
  const [q, setQ] = useState('');
  const [status, setStatus] = useState('');
  const [page, setPage] = useState(1);
  const [perPage, setPerPage] = useState(20);
  const dq = useDebounce(q);
  const nav = useNavigate();

  const params = new URLSearchParams({ page: String(page), per_page: String(perPage) });
  if (dq) params.set('q', dq);
  if (status) params.set('status', status);
  const { data, error, reload } = useApi<ImgPage>(`/api/v1/images?${params}`);

  function fmt(dt: string) {
    const d = new Date(dt);
    return `${String(d.getMonth()+1).padStart(2,'0')}-${String(d.getDate()).padStart(2,'0')} ${String(d.getHours()).padStart(2,'0')}:${String(d.getMinutes()).padStart(2,'0')}`;
  }

  return (
    <>
      <div className="page-header">
        <h1>이미지 목록</h1>
        <button className="btn-primary" onClick={() => nav('/images/import')}>+ 이미지 수집</button>
      </div>
      {error && <div className="error-toast">{error}<button onClick={reload}>재시도</button></div>}
      <div className="card">
        <div className="filter-bar">
          <input placeholder="클래스명 또는 해시 검색..." value={q} onChange={e => { setQ(e.target.value); setPage(1); }} />
          <select value={status} onChange={e => { setStatus(e.target.value); setPage(1); }}>
            <option value="">전체 상태</option>
            <option value="active">활성</option>
            <option value="pending">대기중</option>
            <option value="failed">실패</option>
            <option value="retired">비활성</option>
          </select>
          <div className="per-page">페이지당
            <select value={perPage} onChange={e => { setPerPage(Number(e.target.value)); setPage(1); }}>
              {[10,20,30,50,100].map(n => <option key={n}>{n}</option>)}
            </select>건
          </div>
        </div>

        {/* 그리드 카드 레이아웃 (UI_STANDARD §3) */}
        <div className="img-grid">
          {data?.items.map(img => (
            <div key={img.image_id} className="img-card" onClick={() => nav(`/images/${img.image_id}`)}>
              <div className="thumb">이미지</div>
              <div className="img-info">
                <span>{img.class_name}</span>
                <StatusBadge status={img.status} />
              </div>
              <div style={{ padding: '0 10px 8px', fontSize: 11, color: '#64748b' }}>{fmt(img.created_at)}</div>
            </div>
          ))}
        </div>
        {data?.items.length === 0 && <p className="empty-state">데이터가 없습니다.</p>}
        <Pagination total={data?.total ?? 0} page={page} perPage={perPage} onPage={setPage} onPerPage={n => { setPerPage(n); setPage(1); }} />
      </div>
    </>
  );
}
