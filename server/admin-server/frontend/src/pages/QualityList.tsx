import { useEffect, useState } from 'react';
import { Link } from 'react-router-dom';
import LoadingSpinner from '../components/common/LoadingSpinner';
import ErrorMessage from '../components/common/ErrorMessage';
import Pagination from '../components/common/Pagination';
import ImagePreview from '../components/common/ImagePreview';
import StatusBadge from '../components/common/StatusBadge';
import { imagesApi } from '../api/images';

export default function QualityList() {
  const [items, setItems] = useState<any[]>([]);
  const [page, setPage] = useState(1);
  const [pageSize, setPageSize] = useState(20);
  const [total, setTotal] = useState(0);
  const [error, setError] = useState('');
  const [loading, setLoading] = useState(true);
  useEffect(() => {
    let current = true;
    setLoading(true);
    setError('');
    imagesApi.qualityList({ decision: 'review', page: String(page), page_size: String(pageSize) })
      .then((data: any) => {
        if (current) {
          setItems(data.items ?? []);
          setTotal(data.total ?? 0);
        }
      }).catch((e: Error) => { if (current) setError(e.message); })
      .finally(() => { if (current) setLoading(false); });
    return () => { current = false; };
  }, [page, pageSize]);
  return <>
    <h1>품질 판정 목록</h1>
    <p className="notice">판정 대기 이미지 {total}건</p>
    {error && <ErrorMessage message={error} />}
    {loading ? <LoadingSpinner /> : <div className="image-grid">{items.map(item =>
      <Link className="image-card" to={'/images/' + item.image_id} key={item.quality_id}>
        <ImagePreview id={item.image_id} alt={item.class_name ?? '판정 대기 이미지'} />
        <div className="card-caption"><span>{item.class_name ?? '미할당'}</span><StatusBadge status={item.decision} /></div>
      </Link>
    )}</div>}
    {!loading && !error && !items.length && <p>판정 대기 이미지가 없습니다.</p>}
    <Pagination page={page} total={total} pageSize={pageSize} onPage={setPage} onPageSize={setPageSize} />
  </>;
}
