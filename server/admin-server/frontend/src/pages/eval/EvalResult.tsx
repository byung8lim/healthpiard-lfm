import { useState } from 'react';
import { useNavigate } from 'react-router-dom';
import { useApi } from '../../components/common/hooks';
import Pagination from '../../components/common/Pagination';
import StatusBadge from '../../components/common/StatusBadge';

interface EvalItem { evaluation_id: string; run_label: string; overall_accuracy: number; bleed_class_count: number; status: string; created_at: string; }
interface EvalPage { items: EvalItem[]; total: number; }

export default function EvalResult() {
  const [status, setStatus] = useState('');
  const [page, setPage] = useState(1);
  const [perPage, setPerPage] = useState(20);
  const nav = useNavigate();

  const params = new URLSearchParams({ page: String(page), per_page: String(perPage) });
  if (status) params.set('status', status);
  const { data, error, reload } = useApi<EvalPage>(`/api/v1/evaluations?${params}`);

  function fmt(dt: string) {
    const d = new Date(dt); return `${String(d.getMonth()+1).padStart(2,'0')}-${String(d.getDate()).padStart(2,'0')} ${String(d.getHours()).padStart(2,'0')}:${String(d.getMinutes()).padStart(2,'0')}`;
  }

  return (
    <>
      <div className="page-header"><h1>평가 결과 목록</h1></div>
      {error && <div className="error-toast">{error}<button onClick={reload}>재시도</button></div>}
      <div className="card">
        <div className="filter-bar">
          <select value={status} onChange={e => { setStatus(e.target.value); setPage(1); }}>
            <option value="">전체 상태</option>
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
            <thead><tr><th>학습 실행</th><th>전체 정확도</th><th>블리클래스 수</th><th>상태</th><th>평가일</th><th>액션</th></tr></thead>
            <tbody>
              {data?.items.map(e => (
                <tr key={e.evaluation_id}>
                  <td>{e.run_label}</td>
                  <td>{(e.overall_accuracy*100).toFixed(1)}%</td>
                  <td>{e.bleed_class_count > 0 ? <span style={{ color: '#e53e3e', fontWeight: 600 }}>{e.bleed_class_count}</span> : e.bleed_class_count}</td>
                  <td><StatusBadge status={e.status} /></td>
                  <td>{fmt(e.created_at)}</td>
                  <td style={{ display: 'flex', gap: 6 }}>
                    <button className="btn-secondary" style={{ fontSize: 12, padding: '4px 8px' }} onClick={() => nav(`/evaluations/${e.evaluation_id}/matrix`)}>혼동행렬</button>
                    <button className="btn-secondary" style={{ fontSize: 12, padding: '4px 8px' }} onClick={() => nav(`/evaluations/${e.evaluation_id}/bleed`)}>블리클래스</button>
                  </td>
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
