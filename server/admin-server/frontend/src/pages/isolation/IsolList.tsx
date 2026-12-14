import { useState } from 'react';
import { useNavigate } from 'react-router-dom';
import { useApi, useDebounce } from '../../components/common/hooks';
import Pagination from '../../components/common/Pagination';
import StatusBadge from '../../components/common/StatusBadge';

interface IsolItem { isolation_id: string; class_name: string; reason: string; status: string; created_at: string; }
interface IsolPage { items: IsolItem[]; total: number; }

export default function IsolList() {
  const [q, setQ] = useState('');
  const [status, setStatus] = useState('');
  const [page, setPage] = useState(1);
  const [perPage, setPerPage] = useState(20);
  const dq = useDebounce(q);
  const nav = useNavigate();

  const params = new URLSearchParams({ page: String(page), per_page: String(perPage) });
  if (dq) params.set('q', dq);
  if (status) params.set('status', status);
  const { data, error, reload } = useApi<IsolPage>(`/api/v1/isolation?${params}`);

  function fmt(dt: string) {
    const d = new Date(dt); return `${String(d.getMonth()+1).padStart(2,'0')}-${String(d.getDate()).padStart(2,'0')} ${String(d.getHours()).padStart(2,'0')}:${String(d.getMinutes()).padStart(2,'0')}`;
  }

  return (
    <>
      <div className="page-header">
        <h1>격리 이미지 목록</h1>
        <button className="btn-primary" onClick={() => nav('/isolation/bulk')}>일괄 처리</button>
      </div>
      {error && <div className="error-toast">{error}<button onClick={reload}>재시도</button></div>}
      <div className="card">
        <div className="filter-bar">
          <input placeholder="클래스명 또는 격리 사유 검색..." value={q} onChange={e => { setQ(e.target.value); setPage(1); }} />
          <select value={status} onChange={e => { setStatus(e.target.value); setPage(1); }}>
            <option value="">전체 상태</option>
            <option value="pending">검토 대기</option>
            <option value="approved">승인됨</option>
            <option value="restored">복원됨</option>
          </select>
          <div className="per-page">페이지당
            <select value={perPage} onChange={e => { setPerPage(Number(e.target.value)); setPage(1); }}>
              {[10,20,30,50,100].map(n => <option key={n}>{n}</option>)}
            </select>건
          </div>
        </div>
        <div className="tbl-wrap">
          <table>
            <thead><tr><th>#</th><th>클래스명</th><th>격리 사유</th><th>상태</th><th>격리일</th></tr></thead>
            <tbody>
              {data?.items.map((item, i) => (
                <tr key={item.isolation_id} onClick={() => nav(`/isolation/${item.isolation_id}`)}>
                  <td>{(page-1)*perPage + i + 1}</td>
                  <td>{item.class_name}</td>
                  <td>{item.reason}</td>
                  <td><StatusBadge status={item.status} /></td>
                  <td>{fmt(item.created_at)}</td>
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
