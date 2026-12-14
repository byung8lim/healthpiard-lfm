import { useState } from 'react';
import { useNavigate } from 'react-router-dom';
import { useApi, useDebounce } from '../../components/common/hooks';
import Pagination from '../../components/common/Pagination';
import StatusBadge from '../../components/common/StatusBadge';

interface QualItem { image_id: string; class_name: string; quality_status: string; noise_score: number | null; created_at: string; }
interface QualPage { items: QualItem[]; total: number; }

export default function QualList() {
  const [q, setQ] = useState('');
  const [status, setStatus] = useState('');
  const [page, setPage] = useState(1);
  const [perPage, setPerPage] = useState(20);
  const dq = useDebounce(q);
  const nav = useNavigate();

  const params = new URLSearchParams({ page: String(page), per_page: String(perPage) });
  if (dq) params.set('q', dq);
  if (status) params.set('status', status);
  const { data, error, reload } = useApi<QualPage>(`/api/v1/quality?${params}`);

  function fmt(dt: string) {
    const d = new Date(dt);
    return `${String(d.getMonth()+1).padStart(2,'0')}-${String(d.getDate()).padStart(2,'0')} ${String(d.getHours()).padStart(2,'0')}:${String(d.getMinutes()).padStart(2,'0')}`;
  }

  return (
    <>
      <div className="page-header"><h1>품질 판정 목록</h1></div>
      {error && <div className="error-toast">{error}<button onClick={reload}>재시도</button></div>}
      <div className="card">
        <div className="filter-bar">
          <input placeholder="클래스명 검색..." value={q} onChange={e => { setQ(e.target.value); setPage(1); }} />
          <select value={status} onChange={e => { setStatus(e.target.value); setPage(1); }}>
            <option value="">전체 판정</option>
            <option value="passed">통과</option>
            <option value="failed">실패</option>
            <option value="pending">대기중</option>
          </select>
          <div className="per-page">페이지당
            <select value={perPage} onChange={e => { setPerPage(Number(e.target.value)); setPage(1); }}>
              {[10,20,30,50,100].map(n => <option key={n}>{n}</option>)}
            </select>건
          </div>
        </div>
        <div className="tbl-wrap">
          <table>
            <thead><tr><th>#</th><th>클래스명</th><th>노이즈 점수</th><th>판정</th><th>등록일</th><th>액션</th></tr></thead>
            <tbody>
              {data?.items.map((item, i) => (
                <tr key={item.image_id}>
                  <td>{(page-1)*perPage + i + 1}</td>
                  <td>{item.class_name}</td>
                  <td>{item.noise_score != null ? item.noise_score.toFixed(3) : '—'}</td>
                  <td><StatusBadge status={item.quality_status} /></td>
                  <td>{fmt(item.created_at)}</td>
                  <td><button className="btn-secondary" style={{ fontSize: 12, padding: '4px 10px' }} onClick={() => nav(`/images/${item.image_id}`)}>상세</button></td>
                </tr>
              ))}
              {data?.items.length === 0 && <tr><td colSpan={6} className="empty-state">데이터가 없습니다.</td></tr>}
            </tbody>
          </table>
        </div>
        <Pagination total={data?.total ?? 0} page={page} perPage={perPage} onPage={setPage} onPerPage={n => { setPerPage(n); setPage(1); }} />
      </div>
    </>
  );
}
