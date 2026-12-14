import { useState } from 'react';
import { useNavigate } from 'react-router-dom';
import { useApi } from '../../components/common/hooks';
import Pagination from '../../components/common/Pagination';
import StatusBadge from '../../components/common/StatusBadge';

interface GoldenItem { golden_version_id: string; label: string; item_count: number; status: string; created_at: string; }
interface GoldenPage { items: GoldenItem[]; total: number; }

export default function GoldenList() {
  const [page, setPage] = useState(1);
  const [perPage, setPerPage] = useState(20);
  const nav = useNavigate();

  const params = new URLSearchParams({ page: String(page), per_page: String(perPage) });
  const { data, error, reload } = useApi<GoldenPage>(`/api/v1/golden-sets?${params}`);

  function fmt(dt: string) {
    const d = new Date(dt); return `${String(d.getMonth()+1).padStart(2,'0')}-${String(d.getDate()).padStart(2,'0')} ${String(d.getHours()).padStart(2,'0')}:${String(d.getMinutes()).padStart(2,'0')}`;
  }

  return (
    <>
      <div className="page-header">
        <h1>골든셋 버전 목록</h1>
        <button className="btn-primary" onClick={() => nav('/golden/new')}>+ 골든셋 생성</button>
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
            <thead><tr><th>골든셋명</th><th>이미지 수</th><th>상태</th><th>생성일</th></tr></thead>
            <tbody>
              {data?.items.map(g => (
                <tr key={g.golden_version_id}>
                  <td>{g.label}</td>
                  <td>{g.item_count}</td>
                  <td><StatusBadge status={g.status} /></td>
                  <td>{fmt(g.created_at)}</td>
                </tr>
              ))}
              {data?.items.length === 0 && <tr><td colSpan={4} className="empty-state">데이터가 없습니다.</td></tr>}
            </tbody>
          </table>
        </div>
        <Pagination total={data?.total ?? 0} page={page} perPage={perPage} onPage={setPage} onPerPage={n => { setPerPage(n); setPage(1); }} />
      </div>
    </>
  );
}
