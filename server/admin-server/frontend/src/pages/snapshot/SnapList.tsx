import { useState } from 'react';
import { useNavigate } from 'react-router-dom';
import { useApi, useDebounce } from '../../components/common/hooks';
import Pagination from '../../components/common/Pagination';
import StatusBadge from '../../components/common/StatusBadge';

interface SnapItem { snapshot_id: string; label: string; status: string; class_count: number; image_count: number; created_at: string; }
interface SnapPage { items: SnapItem[]; total: number; }

export default function SnapList() {
  const [q, setQ] = useState('');
  const [status, setStatus] = useState('');
  const [page, setPage] = useState(1);
  const [perPage, setPerPage] = useState(20);
  const dq = useDebounce(q);
  const nav = useNavigate();

  const params = new URLSearchParams({ page: String(page), per_page: String(perPage) });
  if (dq) params.set('q', dq);
  if (status) params.set('status', status);
  const { data, error, reload } = useApi<SnapPage>(`/api/v1/snapshots?${params}`);

  function fmt(dt: string) {
    const d = new Date(dt); return `${String(d.getMonth()+1).padStart(2,'0')}-${String(d.getDate()).padStart(2,'0')} ${String(d.getHours()).padStart(2,'0')}:${String(d.getMinutes()).padStart(2,'0')}`;
  }

  return (
    <>
      <div className="page-header">
        <h1>스냅샷 목록</h1>
        <button className="btn-primary" onClick={() => nav('/snapshots/new')}>+ 스냅샷 생성</button>
      </div>
      {error && <div className="error-toast">{error}<button onClick={reload}>재시도</button></div>}
      <div className="card">
        <div className="filter-bar">
          <input placeholder="스냅샷 검색..." value={q} onChange={e => { setQ(e.target.value); setPage(1); }} />
          <select value={status} onChange={e => { setStatus(e.target.value); setPage(1); }}>
            <option value="">전체 상태</option>
            <option value="draft">임시</option>
            <option value="active">활성</option>
            <option value="retired">비활성</option>
          </select>
          <div className="per-page">페이지당
            <select value={perPage} onChange={e => { setPerPage(Number(e.target.value)); setPage(1); }}>
              {[10,20,30,50,100].map(n => <option key={n}>{n}</option>)}
            </select>건
          </div>
        </div>
        <div className="tbl-wrap">
          <table>
            <thead><tr><th>#</th><th>스냅샷명</th><th>클래스 수</th><th>이미지 수</th><th>상태</th><th>생성일</th></tr></thead>
            <tbody>
              {data?.items.map((s, i) => (
                <tr key={s.snapshot_id} onClick={() => nav(`/snapshots/${s.snapshot_id}`)}>
                  <td>{(page-1)*perPage + i + 1}</td>
                  <td>{s.label}</td>
                  <td>{s.class_count}</td>
                  <td>{s.image_count}</td>
                  <td><StatusBadge status={s.status} /></td>
                  <td>{fmt(s.created_at)}</td>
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
