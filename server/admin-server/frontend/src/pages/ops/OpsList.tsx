import { useState } from 'react';
import { useNavigate } from 'react-router-dom';
import { useApi, useDebounce } from '../../components/common/hooks';
import Pagination from '../../components/common/Pagination';
import StatusBadge from '../../components/common/StatusBadge';

interface OpsItem { operator_id: string; name: string; email: string; role: string; status: string; created_at: string; }
interface OpsPage { items: OpsItem[]; total: number; }

export default function OpsList() {
  const [q, setQ] = useState('');
  const [page, setPage] = useState(1);
  const [perPage, setPerPage] = useState(20);
  const dq = useDebounce(q);
  const nav = useNavigate();

  const params = new URLSearchParams({ page: String(page), per_page: String(perPage) });
  if (dq) params.set('q', dq);
  const { data, error, reload } = useApi<OpsPage>(`/api/v1/operators?${params}`);

  function fmt(dt: string) {
    const d = new Date(dt); return `${d.getFullYear()}-${String(d.getMonth()+1).padStart(2,'0')}-${String(d.getDate()).padStart(2,'0')}`;
  }

  return (
    <>
      <div className="page-header">
        <h1>운영자 목록</h1>
        <button className="btn-primary" onClick={() => nav('/operators/new')}>+ 운영자 등록</button>
      </div>
      {error && <div className="error-toast">{error}<button onClick={reload}>재시도</button></div>}
      <div className="card">
        <div className="filter-bar">
          <input placeholder="이름 또는 이메일 검색..." value={q} onChange={e => { setQ(e.target.value); setPage(1); }} />
          <div className="per-page">페이지당
            <select value={perPage} onChange={e => { setPerPage(Number(e.target.value)); setPage(1); }}>
              {[10,20,30,50,100].map(n => <option key={n}>{n}</option>)}
            </select>건
          </div>
        </div>
        <div className="tbl-wrap">
          <table>
            <thead><tr><th>이름</th><th>이메일</th><th>역할</th><th>상태</th><th>등록일</th></tr></thead>
            <tbody>
              {data?.items.map(o => (
                <tr key={o.operator_id} onClick={() => nav(`/operators/${o.operator_id}`)}>
                  <td>{o.name}</td>
                  <td>{o.email}</td>
                  <td>{o.role}</td>
                  <td><StatusBadge status={o.status} /></td>
                  <td>{fmt(o.created_at)}</td>
                </tr>
              ))}
              {data?.items.length === 0 && <tr><td colSpan={5} className="empty-state">데이터가 없습니다.</td></tr>}
            </tbody>
          </table>
        </div>
        <Pagination total={data?.total ?? 0} page={page} perPage={perPage} onPage={setPage} onPerPage={n => { setPerPage(n); setPage(1); }} />
      </div>
    </>
  );
}
