import { useState } from 'react';
import { useNavigate } from 'react-router-dom';
import { useApi } from '../../components/common/hooks';
import Pagination from '../../components/common/Pagination';
import StatusBadge from '../../components/common/StatusBadge';

interface RelItem { release_id: string; version: string; overall_accuracy: number | null; status: string; created_at: string; }
interface RelPage { items: RelItem[]; total: number; }

export default function RelList() {
  const [status, setStatus] = useState('');
  const [page, setPage] = useState(1);
  const [perPage, setPerPage] = useState(20);
  const nav = useNavigate();

  const params = new URLSearchParams({ page: String(page), per_page: String(perPage) });
  if (status) params.set('status', status);
  const { data, error, reload } = useApi<RelPage>(`/api/v1/releases?${params}`);

  function fmt(dt: string) {
    const d = new Date(dt); return `${String(d.getMonth()+1).padStart(2,'0')}-${String(d.getDate()).padStart(2,'0')} ${String(d.getHours()).padStart(2,'0')}:${String(d.getMinutes()).padStart(2,'0')}`;
  }

  return (
    <>
      <div className="page-header">
        <h1>릴리스 목록</h1>
        <button className="btn-primary" onClick={() => nav('/releases/build')}>+ 릴리스 빌드</button>
      </div>
      {error && <div className="error-toast">{error}<button onClick={reload}>재시도</button></div>}
      <div className="card">
        <div className="filter-bar">
          <select value={status} onChange={e => { setStatus(e.target.value); setPage(1); }}>
            <option value="">전체 상태</option>
            <option value="draft">임시</option>
            <option value="pending">승인 대기</option>
            <option value="approved">승인됨</option>
            <option value="released">배포됨</option>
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
            <thead><tr><th>버전</th><th>전체 정확도</th><th>상태</th><th>생성일</th></tr></thead>
            <tbody>
              {data?.items.map(r => (
                <tr key={r.release_id} onClick={() => nav(`/releases/${r.release_id}`)}>
                  <td><strong>{r.version}</strong></td>
                  <td>{r.overall_accuracy != null ? `${(r.overall_accuracy*100).toFixed(1)}%` : '—'}</td>
                  <td><StatusBadge status={r.status} /></td>
                  <td>{fmt(r.created_at)}</td>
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
