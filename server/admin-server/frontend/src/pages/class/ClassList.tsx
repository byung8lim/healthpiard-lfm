import { useState } from 'react';
import { useNavigate } from 'react-router-dom';
import { useApi, useDebounce } from '../../components/common/hooks';
import Pagination from '../../components/common/Pagination';
import StatusBadge from '../../components/common/StatusBadge';

interface ClassItem { class_id: string; display_name: string; code: string; image_count: number; accuracy: number | null; status: string; }
interface ClassPage { items: ClassItem[]; total: number; }

export default function ClassList() {
  const [q, setQ] = useState('');
  const [status, setStatus] = useState('');
  const [page, setPage] = useState(1);
  const [perPage, setPerPage] = useState(20);
  const dq = useDebounce(q);
  const nav = useNavigate();

  const params = new URLSearchParams({ page: String(page), per_page: String(perPage) });
  if (dq) params.set('q', dq);
  if (status) params.set('status', status);
  const { data, error, reload } = useApi<ClassPage>(`/api/v1/classes?${params}`);

  return (
    <>
      <div className="page-header">
        <h1>클래스 목록</h1>
        <button className="btn-primary" onClick={() => nav('/classes/new')}>+ 클래스 등록</button>
      </div>
      {error && <div className="error-toast">{error}<button onClick={reload}>재시도</button></div>}
      <div className="card">
        <div className="filter-bar">
          <input placeholder="클래스명 또는 코드 검색..." value={q} onChange={e => { setQ(e.target.value); setPage(1); }} />
          <select value={status} onChange={e => { setStatus(e.target.value); setPage(1); }}>
            <option value="">전체 상태</option>
            <option value="active">활성</option>
            <option value="warning">경고</option>
            <option value="retired">비활성</option>
          </select>
          <div className="per-page">
            페이지당
            <select value={perPage} onChange={e => { setPerPage(Number(e.target.value)); setPage(1); }}>
              {[10,20,30,50,100].map(n => <option key={n}>{n}</option>)}
            </select>건
          </div>
        </div>
        <div className="tbl-wrap">
          <table>
            <thead><tr><th>#</th><th>클래스명</th><th>코드</th><th>이미지 수</th><th>정확도</th><th>상태</th></tr></thead>
            <tbody>
              {data?.items.map((c, i) => (
                <tr key={c.class_id} onClick={() => nav(`/classes/${c.class_id}`)}>
                  <td>{(page-1)*perPage + i + 1}</td>
                  <td>{c.display_name}</td>
                  <td>{c.code}</td>
                  <td>{c.image_count}</td>
                  <td>{c.accuracy != null ? `${(c.accuracy*100).toFixed(1)}%` : '—'}</td>
                  <td><StatusBadge status={c.status} /></td>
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
