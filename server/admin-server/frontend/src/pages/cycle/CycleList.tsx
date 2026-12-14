import { useState } from 'react';
import { useNavigate } from 'react-router-dom';
import { useApi } from '../../components/common/hooks';
import Pagination from '../../components/common/Pagination';
import StatusBadge from '../../components/common/StatusBadge';

interface CycleItem { cycle_id: string; label: string; status: string; iteration: number; started_at: string; }
interface CyclePage { items: CycleItem[]; total: number; }

export default function CycleList() {
  const [status, setStatus] = useState('');
  const [page, setPage] = useState(1);
  const [perPage, setPerPage] = useState(20);
  const nav = useNavigate();

  const params = new URLSearchParams({ page: String(page), per_page: String(perPage) });
  if (status) params.set('status', status);
  const { data, error, reload } = useApi<CyclePage>(`/api/v1/cycles?${params}`);

  function fmt(dt: string) {
    const d = new Date(dt); return `${String(d.getMonth()+1).padStart(2,'0')}-${String(d.getDate()).padStart(2,'0')} ${String(d.getHours()).padStart(2,'0')}:${String(d.getMinutes()).padStart(2,'0')}`;
  }

  return (
    <>
      <div className="page-header"><h1>학습 사이클 목록</h1></div>
      {error && <div className="error-toast">{error}<button onClick={reload}>재시도</button></div>}
      <div className="card">
        <div className="filter-bar">
          <select value={status} onChange={e => { setStatus(e.target.value); setPage(1); }}>
            <option value="">전체 상태</option>
            <option value="running">실행중</option>
            <option value="paused">일시정지</option>
            <option value="done">완료</option>
            <option value="failed">실패</option>
          </select>
          <div className="per-page">페이지당
            <select value={perPage} onChange={e => { setPerPage(Number(e.target.value)); setPage(1); }}>
              {[10,20,30,50,100].map(n => <option key={n}>{n}</option>)}
            </select>건
          </div>
        </div>
        <div className="tbl-wrap">
          <table>
            <thead><tr><th>사이클명</th><th>반복 횟수</th><th>시작일</th><th>상태</th></tr></thead>
            <tbody>
              {data?.items.map(c => (
                <tr key={c.cycle_id} onClick={() => nav(`/cycles/${c.cycle_id}`)}>
                  <td>{c.label}</td>
                  <td>{c.iteration}</td>
                  <td>{fmt(c.started_at)}</td>
                  <td><StatusBadge status={c.status} /></td>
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
