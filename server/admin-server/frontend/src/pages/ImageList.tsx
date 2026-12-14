import { useEffect, useState } from 'react';
import { Link } from 'react-router-dom';
import LoadingSpinner from '../components/common/LoadingSpinner';
import ErrorMessage from '../components/common/ErrorMessage';
import Pagination from '../components/common/Pagination';
import ImagePreview from '../components/common/ImagePreview';
import StatusBadge from '../components/common/StatusBadge';
import useSearch from '../components/common/useSearch';
import { imagesApi } from '../api/images';
import { classesApi } from '../api/classes';

export default function ImageList() {
  const [items, setItems] = useState<any[]>([]);
  const [total, setTotal] = useState(0);
  const [page, setPage] = useState(1);
  const [pageSize, setPageSize] = useState(20);
  const [classId, setClassId] = useState('');
  const [assigned, setAssigned] = useState('');
  const [status, setStatus] = useState('');
  const [search, setSearch] = useState('');
  const [classes, setClasses] = useState<any[]>([]);
  const [classError, setClassError] = useState('');
  const [err, setErr] = useState('');
  const [loading, setLoading] = useState(true);
  const q = useSearch(search, setPage);

  useEffect(() => {
    let current = true;
    async function loadOptions() {
      const options = [];
      for (let index = 1; current; index++) {
        const response: any = await classesApi.list({ page: String(index), page_size: String(pageSize) });
        const rows = response.items ?? [];
        options.push(...rows);
        if (!rows.length || options.length >= (response.total ?? options.length)) break;
      }
      if (current) setClasses(options);
    }
    loadOptions().catch(error => { if (current) setClassError(error.message); });
    return () => { current = false; };
  }, [pageSize]);

  useEffect(() => {
    let current = true;
    setLoading(true);
    setErr('');
    imagesApi.list({ page: String(page), page_size: String(pageSize), class_id: classId, assigned, status, q })
      .then((response: any) => {
        if (current) {
          setItems(response.items ?? []);
          setTotal(response.total ?? 0);
        }
      }).catch(error => { if (current) setErr(error.message); })
      .finally(() => { if (current) setLoading(false); });
    return () => { current = false; };
  }, [page, pageSize, classId, assigned, status, q]);

  return <>
    <div className="page-heading">
      <h1>이미지 목록</h1><Link className="button-link" to="/images/import">이미지 수집</Link>
    </div>
    <div className="filters">
      <input aria-label="이미지 검색" placeholder="이미지 검색..." value={search} onChange={e => setSearch(e.target.value)} />
      <label>클래스 <select value={classId} onChange={e => { setClassId(e.target.value); setPage(1); }}>
        <option value="">전체</option>
        {classes.filter(item => item.display_name).map(item => <option key={item.class_id} value={item.class_id}>{item.display_name}</option>)}
      </select></label>
      <label>상태 <select value={status} onChange={e => { setStatus(e.target.value); setPage(1); }}>
        <option value="">전체</option><option value="active">활성</option><option value="isolated">격리됨</option><option value="pending">대기중</option>
      </select></label>
      <label>배치 <select value={assigned} onChange={e => { setAssigned(e.target.value); setPage(1); }}>
        <option value="">전체</option><option value="true">할당됨</option><option value="false">미할당</option>
      </select></label>
    </div>
    {classError && <ErrorMessage message={classError} />}
    {err && <ErrorMessage message={err} />}
    {loading ? <LoadingSpinner /> : <div className="image-grid">
      {items.map(item => <Link className="image-card" to={'/images/' + item.image_id} key={item.image_id}>
        <ImagePreview id={item.image_id} alt={item.original_name || item.class_name || '이미지'} />
        <div className="card-caption"><span>{item.class_name ?? '미할당'}</span><StatusBadge status={item.quality_status ?? item.status} /></div>
      </Link>)}
    </div>}
    {!loading && !err && !items.length && <p>이미지가 없습니다.</p>}
    <Pagination page={page} total={total} pageSize={pageSize} onPage={setPage} onPageSize={setPageSize} />
  </>;
}
