import { useEffect, useState } from 'react';
import { Link } from 'react-router-dom';
import Panel from '../components/common/Panel';
import LoadingSpinner from '../components/common/LoadingSpinner';
import ErrorMessage from '../components/common/ErrorMessage';
import Pagination from '../components/common/Pagination';
import StatusBadge from '../components/common/StatusBadge';
import { percent, shortDate } from '../components/common/format';
import { trainingApi } from '../api/training';

const STATUS_OPTIONS = [
  ['', '전체'],
  ['queued', '대기중'],
  ['running', '실행중'],
  ['done', '완료'],
  ['failed', '실패'],
];

const COLUMNS = ['학습 ID', '스냅샷', '시작일시', '완료일시', '에포크', '정확도', 'TFLite 정확도', '상태', '액션'];

export default function TrainingList() {
  const [items, setItems] = useState<any[]>([]);
  const [total, setTotal] = useState(0);
  const [page, setPage] = useState(1);
  const [pageSize, setPageSize] = useState(20);
  const [status, setStatus] = useState('');
  const [err, setErr] = useState('');
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    let current = true;
    setLoading(true); setErr('');
    const p: Record<string, string> = { page: String(page), page_size: String(pageSize) };
    if (status) p.status = status;
    trainingApi.list(p)
      .then((d: any) => { if (current) { setItems(d?.items ?? []); setTotal(d?.total ?? 0); } })
      .catch((e: Error) => { if (current) setErr(e.message); })
      .finally(() => { if (current) setLoading(false); });
    return () => { current = false; };
  }, [page, pageSize, status]);

  return (
    <>
      <div className="page-heading">
        <h1>학습 목록</h1>
        <Link className="button-link" to="/training/new">새 학습 실행</Link>
      </div>
      <div className="filters">
        <label>상태 <select value={status} onChange={e => { setStatus(e.target.value); setPage(1); }}>
          {STATUS_OPTIONS.map(([v, l]) => <option key={v} value={v}>{l}</option>)}
        </select></label>
      </div>
      {err && <ErrorMessage message={err} />}
      <Panel title="">
        {loading ? <LoadingSpinner /> : (
          <table className="data-table">
            <thead><tr>{COLUMNS.map(col => <th key={col}>{col}</th>)}</tr></thead>
            <tbody>
              {items.map(run => (
                <tr key={run.run_id}>
                  <td style={{ fontFamily: 'monospace', fontSize: 13 }}>{run.display_id ?? run.run_id?.slice(0, 10) ?? '—'}</td>
                  <td>{run.snapshot_name ?? run.snapshot_id?.slice(0, 8) ?? '—'}</td>
                  <td>{shortDate(run.started_at)}</td>
                  <td>{shortDate(run.finished_at) ?? '—'}</td>
                  <td>{run.epochs == null ? '—' : (run.current_epoch ?? 0) + '/' + run.epochs}</td>
                  <td>{percent(run.accuracy)}</td>
                  <td>{percent(run.tflite_accuracy)}</td>
                  <td><StatusBadge status={run.status ?? run.state} /></td>
                  <td><Link to={'/training/' + run.run_id}>상세</Link></td>
                </tr>
              ))}
            </tbody>
          </table>
        )}
        {!loading && !err && items.length === 0 && <p style={{ color: '#64748b', padding: 12 }}>학습 이력이 없습니다.</p>}
        <Pagination page={page} total={total} pageSize={pageSize} onPage={setPage} onPageSize={setPageSize} />
      </Panel>
    </>
  );
}
