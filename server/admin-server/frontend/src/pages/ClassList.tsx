import { useEffect, useState } from 'react';
import { Link } from 'react-router-dom';
import Panel from '../components/common/Panel';
import LoadingSpinner from '../components/common/LoadingSpinner';
import ErrorMessage from '../components/common/ErrorMessage';
import Pagination from '../components/common/Pagination';
import StatusBadge from '../components/common/StatusBadge';
import useSearch from '../components/common/useSearch';
import { percent } from '../components/common/format';
import { classesApi } from '../api/classes';

const filters = [['', '전체'], ['normal', '정상'], ['bleed', '블리-클래스'], ['fail', '미달']];
const columns = ['클래스명', '이미지 수', '품질통과율', '정확도(%)', 'TFLite 정확도', '상태', '액션'];

export default function ClassList() {
  const [items, setItems] = useState<any[]>([]);
  const [total, setTotal] = useState(0);
  const [page, setPage] = useState(1);
  const [pageSize, setPageSize] = useState(20);
  const [search, setSearch] = useState('');
  const [filter, setFilter] = useState('');
  const [err, setErr] = useState('');
  const [loading, setLoading] = useState(true);
  const q = useSearch(search, setPage);

  useEffect(() => {
    let current = true;
    setLoading(true);
    setErr('');
    classesApi.list({ page: String(page), page_size: String(pageSize), q, filter })
      .then((response: any) => {
        if (current) {
          setItems(response.items ?? []);
          setTotal(response.total ?? 0);
        }
      }).catch(error => { if (current) setErr(error.message); })
      .finally(() => { if (current) setLoading(false); });
    return () => { current = false; };
  }, [page, pageSize, q, filter]);

  return <>
    <div className="page-heading">
      <h1>클래스 목록</h1><Link className="button-link" to="/classes/new">새 클래스 등록</Link>
    </div>
    <div className="filters">
      <input aria-label="클래스명 검색" placeholder="클래스명 검색..." value={search} onChange={event => setSearch(event.target.value)} />
    </div>
    <div className="filters">
      {filters.map(([value, label]) => <button key={value} aria-pressed={value === filter} onClick={() => {
        setFilter(value);
        setPage(1);
      }}>{label}</button>)}
    </div>
    {err && <ErrorMessage message={err} />}
    <Panel title="">
      {loading ? <LoadingSpinner /> : <table className="data-table">
        <thead><tr>{columns.map(label => <th key={label}>{label}</th>)}</tr></thead>
        <tbody>{items.map(item => <tr key={item.class_id}>
          <td>{item.display_name ?? '—'}</td><td>{item.image_count ?? '—'}</td>
          <td>{percent(item.quality_pass_rate)}</td><td>{percent(item.accuracy)}</td>
          <td>{percent(item.tflite_accuracy)}</td><td><StatusBadge status={item.quality_status ?? item.lifecycle_state} /></td>
          <td><Link to={'/classes/' + item.class_id}>상세</Link></td>
        </tr>)}</tbody>
      </table>}
      {!loading && !err && !items.length && <p>등록된 클래스가 없습니다.</p>}
      <Pagination page={page} total={total} pageSize={pageSize} onPage={setPage} onPageSize={setPageSize} />
    </Panel>
  </>;
}
