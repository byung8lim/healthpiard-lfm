import { useState } from 'react';
import { useNavigate } from 'react-router-dom';
import { useApi, useDebounce } from '../../components/common/hooks';
import Pagination from '../../components/common/Pagination';
import StatusBadge from '../../components/common/StatusBadge';

interface TrainItem { run_id: string; snapshot_label: string; status: string; accuracy: number | null; started_at: string; }
interface TrainPage { items: TrainItem[]; total: number; }

export default function TrainList() {
  const [status, setStatus] = useState('');
  const [page, setPage] = useState(1);
  const [perPage, setPerPage] = useState(20);
  const nav = useNavigate();

  const params = new URLSearchParams({ page: String(page), per_page: String(perPage) });
  if (status) params.set('status', status);
  const { data, error, reload } = useApi<TrainPage>(`/api/v1/training?${params}`);

  function fmt(dt: string | null) {
    if (!dt) return '—';
    const d = new Date(dt); return `${String(d.getMonth()+1).padStart(2,'0')}-${String(d.getDate()).padStart(2,'0')} ${String(d.getHours()).padStart(2,'0')}:${String(d.getMinutes()).padStart(2,'0')}`;
  }

  return (
    <>
      <div className="page-header">
        <h1>학습 목록</h1>
        <button className="btn-primary" onClick={() => nav('/training/new')}>+ 학습 시작</button>
      </div>
      {error && <div className="error-toast">{error}<button onClick={reload}>재시도</button></div>}
      <div className="card">
        <div className="filter-bar">
          <select value={status} onChange={e => { setStatus(e.target.value); setPage(1); }}>
            <option value="">전체 상태</option>
            <option value="pending">대기중</option>
            <option value="running">실행중</option>
            <option value="succeeded">완료</option>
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
            <thead><tr><th>학습 ID</th><th>스냅샷</th><th>시작일</th><th>정확도</th><th>상태</th></tr></thead>
            <tbody>
              {data?.items.map(r => (
                <tr key={r.run_id} onClick={() => nav(`/training/${r.run_id}`)}>
                  <td style={{ fontFamily: 'monospace' }}>{r.run_id.slice(0, 8)}…</td>
                  <td>{r.snapshot_label}</td>
                  <td>{fmt(r.started_at)}</td>
                  <td>{r.accuracy != null ? `${(r.accuracy*100).toFixed(1)}%` : '—'}</td>
                  <td><StatusBadge status={r.status} /></td>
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
