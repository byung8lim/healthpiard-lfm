import { useState } from 'react';
import { useApi } from '../../components/common/hooks';
import Pagination from '../../components/common/Pagination';

interface HistoryItem { change_id: string; namespace: string; key: string; old_value: string; new_value: string; operator_name: string; changed_at: string; }
interface HistoryPage { items: HistoryItem[]; total: number; }

const KEY_LABEL: Record<string, string> = {
  'train.min_class_accuracy': '클래스별 최소 정확도', 'train.epochs': '학습 에폭 수', 'train.learning_rate': '학습률',
};

export default function CfgHistory() {
  const [page, setPage] = useState(1);
  const [perPage, setPerPage] = useState(20);

  const params = new URLSearchParams({ page: String(page), per_page: String(perPage) });
  const { data, error, reload } = useApi<HistoryPage>(`/api/v1/config/history?${params}`);

  function fmt(dt: string) {
    const d = new Date(dt); return `${String(d.getMonth()+1).padStart(2,'0')}-${String(d.getDate()).padStart(2,'0')} ${String(d.getHours()).padStart(2,'0')}:${String(d.getMinutes()).padStart(2,'0')}`;
  }

  return (
    <>
      <div className="page-header">
        <h1>설정 변경 이력</h1>
        <button className="btn-secondary" onClick={() => window.location.href = '/config'}>← 설정</button>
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
            <thead><tr><th>설정 항목</th><th>이전 값</th><th>변경값</th><th>변경자</th><th>변경일</th></tr></thead>
            <tbody>
              {data?.items.map(h => (
                <tr key={h.change_id}>
                  <td>{KEY_LABEL[`${h.namespace}.${h.key}`] ?? h.key}</td>
                  <td><code style={{ color: '#e53e3e', fontSize: 12 }}>{h.old_value}</code></td>
                  <td><code style={{ color: '#2d7a4f', fontSize: 12 }}>{h.new_value}</code></td>
                  <td>{h.operator_name}</td>
                  <td>{fmt(h.changed_at)}</td>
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
