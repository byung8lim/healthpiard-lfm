import { useState } from 'react';
import { useNavigate } from 'react-router-dom';
import { useApi } from '../../components/common/hooks';
import Pagination from '../../components/common/Pagination';

interface RoleItem { role_id: string; name: string; description: string; capability_count: number; operator_count: number; created_at: string; }
interface RolePage { items: RoleItem[]; total: number; }

export default function RoleList() {
  const [page, setPage] = useState(1);
  const [perPage, setPerPage] = useState(20);
  const nav = useNavigate();

  const params = new URLSearchParams({ page: String(page), per_page: String(perPage) });
  const { data, error, reload } = useApi<RolePage>(`/api/v1/roles?${params}`);

  function fmt(dt: string) {
    const d = new Date(dt); return `${d.getFullYear()}-${String(d.getMonth()+1).padStart(2,'0')}-${String(d.getDate()).padStart(2,'0')}`;
  }

  return (
    <>
      <div className="page-header">
        <h1>역할(Role) 목록</h1>
        <button className="btn-primary" onClick={() => nav('/roles/new')}>+ 역할 생성</button>
      </div>
      {error && <div className="error-toast">{error}<button onClick={reload}>재시도</button></div>}
      <div className="card">
        <div className="filter-bar">
          <div className="per-page">페이지당
            <select value={perPage} onChange={e => { setPerPage(Number(e.target.value)); setPage(1); }}>
              {[10,20,30,50,100].map(n => <option key={n}>{n}</option>)}
            </select>건
          </div>
        </div>
        <div className="tbl-wrap">
          <table>
            <thead><tr><th>역할명</th><th>설명</th><th>Capability 수</th><th>운영자 수</th><th>생성일</th></tr></thead>
            <tbody>
              {data?.items.map(r => (
                <tr key={r.role_id} onClick={() => nav(`/roles/${r.role_id}`)}>
                  <td><strong>{r.name}</strong></td>
                  <td style={{ color: '#64748b', fontSize: 13 }}>{r.description}</td>
                  <td><span className="badge badge-info">{r.capability_count}개</span></td>
                  <td>{r.operator_count}명</td>
                  <td>{fmt(r.created_at)}</td>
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
