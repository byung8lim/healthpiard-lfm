import { useEffect, useState } from 'react';
import { Link, useParams } from 'react-router-dom';
import Panel from '../components/common/Panel';
import LoadingSpinner from '../components/common/LoadingSpinner';
import ErrorMessage from '../components/common/ErrorMessage';
import ImagePreview from '../components/common/ImagePreview';
import StatusBadge from '../components/common/StatusBadge';
import { percent } from '../components/common/format';
import { classesApi } from '../api/classes';

interface Confusion {
  display_name: string;
  fp_count: number;
  impact?: number;
}

export default function ClassDetail() {
  const { id } = useParams();
  const [data, setData] = useState<any>(null);
  const [confusion, setConfusion] = useState<Confusion[]>();
  const [error, setError] = useState('');
  const [confusionError, setConfusionError] = useState('');
  const [actionError, setActionError] = useState('');
  const [activating, setActivating] = useState(false);

  useEffect(() => {
    if (!id) return;
    let current = true;
    setData(null);
    setConfusion(undefined);
    setError('');
    setConfusionError('');
    classesApi.get(id).then(value => { if (current) setData(value); })
      .catch((e: Error) => { if (current) setError(e.message); });
    classesApi.confusion(id).then(value => { if (current) setConfusion((value as any)?.items ?? []); })
      .catch((e: Error) => { if (current) setConfusionError(e.message); });
    return () => { current = false; };
  }, [id]);

  async function activate() {
    if (!id) return;
    setActivating(true);
    setActionError('');
    try {
      await classesApi.activate(id);
      const updated = await classesApi.get(id);
      setData((previous: any) => previous?.class_id === id ? updated : previous);
    } catch (e) {
      setActionError((e as Error).message);
    } finally {
      setActivating(false);
    }
  }

  if (error) return <ErrorMessage message={error} />;
  if (!data) return <LoadingSpinner />;
  return <>
    <div className="page-heading">
      <h1>클래스 상세</h1><Link to="/classes">목록</Link>
    </div>
    {actionError && <ErrorMessage message={actionError} />}
    <div className="detail-grid">
      <Panel title="기본 정보">
        <div className="filters"><h2>{data.display_name ?? '—'}</h2><StatusBadge status={data.quality_status ?? data.lifecycle_state} /></div>
        <dl className="detail-metrics">
          <div><dt>총 이미지 수</dt><dd>{data.image_count ?? '—'}</dd></div>
          <div><dt>품질 통과율</dt><dd>{percent(data.quality_pass_rate)}</dd></div>
          <div><dt>정확도(%)</dt><dd>{percent(data.accuracy)}</dd></div>
          <div><dt>TFLite 정확도</dt><dd>{percent(data.tflite_accuracy)}</dd></div>
        </dl>
        <h3>대표 이미지 샘플</h3>
        <div className="sample-grid">{(data.sample_image_ids ?? []).slice(0, 3).map((imageId: string) =>
          <Link to={'/images/' + imageId} key={imageId}><ImagePreview id={imageId} alt={data.display_name ?? '대표 이미지'} /></Link>
        )}</div>
        {!data.sample_image_ids?.length && <p>대표 이미지가 없습니다.</p>}
        {data.lifecycle_state === 'draft' && <button disabled={activating} onClick={activate}>클래스 활성화</button>}
      </Panel>
      <div className="section-stack">
        <Panel title="혼동 현황">
          {confusionError ? <ErrorMessage message={confusionError} /> : !confusion ? <LoadingSpinner /> :
            <table className="data-table"><thead><tr><th>혼동 클래스명</th><th>FP 건수</th><th>영향도(%)</th></tr></thead>
              <tbody>{confusion.map(item => <tr key={item.display_name}>
                <td>{item.display_name}</td><td>{item.fp_count}</td><td>{percent(item.impact)}</td>
              </tr>)}</tbody>
            </table>}
          {confusion?.length === 0 && <p>혼동 기록이 없습니다.</p>}
        </Panel>
        <Panel title="격리 이미지"><strong className="danger-text">{data.isolated_image_count ?? '—'}장</strong></Panel>
      </div>
    </div>
  </>;
}
