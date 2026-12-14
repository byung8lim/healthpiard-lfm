import { useEffect, useState } from 'react';
import { useParams, Link } from 'react-router-dom';
import Panel from '../components/common/Panel';
import LoadingSpinner from '../components/common/LoadingSpinner';
import ErrorMessage from '../components/common/ErrorMessage';
import ImagePreview from '../components/common/ImagePreview';
import { shortDate, percent } from '../components/common/format';
import { imagesApi } from '../api/images';

interface Prediction {
  display_name: string;
  probability: number;
}

export default function ImageDetail() {
  const { id } = useParams();
  const [data, setData] = useState<any>(null);
  const [error, setError] = useState('');
  const [predictions, setPredictions] = useState<Prediction[]>();
  const [predictionError, setPredictionError] = useState('');

  useEffect(() => {
    if (!id) return;
    let current = true;
    setData(null);
    setError('');
    setPredictionError('');
    setPredictions(undefined);
    imagesApi.get(id).then(response => { if (current) setData(response); })
      .catch((e: Error) => { if (current) setError(e.message); });
    imagesApi.predictions(id).then(response => { if (current) setPredictions((response as any)?.items ?? []); })
      .catch((e: Error) => { if (current) setPredictionError(e.message); });
    return () => { current = false; };
  }, [id]);

  if (error) return <ErrorMessage message={error} />;
  if (!data || !id) return <LoadingSpinner />;
  return <>
    <h1>이미지 상세</h1>
    <div className="detail-grid">
      <Panel title="이미지 원본"><ImagePreview id={id} alt={data.original_name ?? '이미지 원본'} /></Panel>
      <div className="section-stack">
        <Panel title="이미지 정보">
          <dl className="detail-metrics">
            <div><dt>현재 라벨</dt><dd>{data.display_name ?? '미할당'}</dd></div>
            <div><dt>등록일</dt><dd>{shortDate(data.created_at, true)}</dd></div>
            <div><dt>배치 ID</dt><dd>{data.batch_id ?? '—'}</dd></div>
            <div><dt>파일명</dt><dd>{data.original_name ?? '—'}</dd></div>
          </dl>
        </Panel>
        <Panel title="모델 예측 결과">
          {predictionError ? <ErrorMessage message={predictionError} /> : !predictions ? <LoadingSpinner /> :
            predictions.length ? <table className="data-table">
              <thead><tr><th>클래스</th><th>확률(%)</th></tr></thead>
              <tbody>{predictions.slice(0, 3).map((item, index) => <tr key={index}>
                <td>{item.display_name}</td><td>{percent(item.probability)}</td>
              </tr>)}</tbody>
            </table> : <p>예측 결과 없음</p>}
        </Panel>
        <div><Link className="button-link" to="/images">목록</Link></div>
      </div>
    </div>
  </>;
}
