import { useState } from 'react';
import { useNavigate } from 'react-router-dom';
import { useApi, useDebounce } from '../../components/common/hooks';
import Pagination from '../../components/common/Pagination';
import StatusBadge from '../../components/common/StatusBadge';

interface FeedItem { event_id: string; class_name: string; feedback_type: string; status: string; created_at: string; }
interface FeedPage { items: FeedItem[]; total: number; }

const TYPE_LABEL: Record<string, string> = { misclassified: '오분류', noisy: '노이즈', low_quality: '저품질', correct: '정상' };

export default function FeedList() {
  const [q, setQ] = useState('');
  const [status, setStatus] = useState('');
  const [page, setPage] = useState(1);
  const [perPage, setPerPage] = useState(20);
  const dq = useDebounce(q);
  const nav = useNavigate();

  const params = new URLSearchParams({ page: String(page), per_page: String(perPage) });
  if (dq) params.set('q', dq);
  if (status) params.set('status', status);
  const { data, error, reload } = useApi<FeedPage>(`/api/v1/field-feedback?${params}`);

  function fmt(dt: string) {
    const d = new Date(dt); return `${String(d.getMonth()+1).padStart(2,'0')}-${String(d.getDate()).padStart(2,'0')} ${String(d.getHours()).padStart(2,'0')}:${String(d.getMinutes()).padStart(2,'0')}`;
  }

  return (
    <>
      <div className="page-header">
        <h1>현장 피드백 목록</h1>
        <button className="btn-secondary" onClick={() => nav('/feedback/impact')}>영향 분석 →</button>
      </div>
      {error && <div className="error-toast">{error}<button onClick={reload}>재시도</button></div>}
      <div className="card">
        <div className="filter-bar">
          <input placeholder="클래스명 검색..." value={q} onChange={e => { setQ(e.target.value); setPage(1); }} />
          <select value={status} onChange={e => { setStatus(e.target.value); setPage(1); }}>
            <option value="">전체 상태</option>
            <option value="pending">검증 대기</option>
            <option value="verified">검증 완료</option>
            <option value="rejected">거부됨</option>
          </select>
          <div className="per-page">페이지당
            <select value={perPage} onChange={e => { setPerPage(Number(e.target.value)); setPage(1); }}>
              {[10,20,30,50,100].map(n => <option key={n}>{n}</option>)}
            </select>건
          </div>
        </div>
        <div className="tbl-wrap">
          <table>
            <thead><tr><th>클래스명</th><th>피드백 유형</th><th>상태</th><th>접수일</th><th>액션</th></tr></thead>
            <tbody>
              {data?.items.map(f => (
                <tr key={f.event_id}>
                  <td>{f.class_name}</td>
                  <td>{TYPE_LABEL[f.feedback_type] ?? f.feedback_type}</td>
                  <td><StatusBadge status={f.status} /></td>
                  <td>{fmt(f.created_at)}</td>
                  <td>
                    {f.status === 'pending' && (
                      <button className="btn-secondary" style={{ fontSize: 12, padding: '4px 8px' }} onClick={() => nav(`/feedback/${f.event_id}/verify`)}>맹검 검증</button>
                    )}
                  </td>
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
