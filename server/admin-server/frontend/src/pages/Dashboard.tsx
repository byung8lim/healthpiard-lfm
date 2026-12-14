import { useEffect, useState, type CSSProperties } from 'react';
import { Link } from 'react-router-dom';
import Panel from '../components/common/Panel';
import LoadingSpinner from '../components/common/LoadingSpinner';
import ErrorMessage from '../components/common/ErrorMessage';
import StatusBadge from '../components/common/StatusBadge';
import { shortDate } from '../components/common/format';
import { operatorsApi } from '../api/operators';

interface Summary {
  action_items?: { kind: string; count: number; description?: string }[];
  class_count?: number;
  active_class_count?: number;
  image_count?: number;
  isolated_image_count?: number;
  active_release?: { version?: string; release_id?: string };
  tflite_drop?: number;
  bleed_count?: number;
  recent_events?: { occurred_at: string; description: string; stage?: string; actor?: string; status?: string }[];
}

const actions: Record<string, { title: string; description: string; link: string; color: string }> = {
  bleed: { title: '블리-클래스 격리', description: '감지된 블리-클래스를 검토합니다.', link: '/evaluations', color: '#e53e3e' },
  quality: { title: '품질 판정 대기', description: '검토가 필요한 이미지를 확인합니다.', link: '/quality', color: '#b56805' },
  release: { title: '릴리스 승인 대기', description: '릴리스 후보의 품질 기준을 확인합니다.', link: '/releases', color: '#b56805' },
  training: { title: '학습 진행 중', description: '실행 중인 학습의 진행 상태를 확인합니다.', link: '/training', color: '#3182ce' },
};

export default function Dashboard() {
  const [data, setData] = useState<Summary>();
  const [error, setError] = useState('');
  useEffect(() => {
    let current = true;
    operatorsApi.dashboard().then(value => { if (current) setData(value as Summary); })
      .catch((e: Error) => { if (current) setError(e.message); });
    return () => { current = false; };
  }, []);
  if (error) return <ErrorMessage message={error} />;
  if (!data) return <LoadingSpinner />;

  const kpis = [
    ['총 클래스', data.class_count, data.active_class_count == null ? '' : '활성 ' + data.active_class_count + '개'],
    ['수집 이미지', data.image_count, '등록된 이미지'],
    ['격리 이미지', data.isolated_image_count, '현재 격리 중'],
    ['활성 릴리스', data.active_release?.version ?? data.active_release?.release_id?.slice(0, 8), '현재 배포'],
    ['TFLite 하락', data.tflite_drop == null ? null : (100 * data.tflite_drop).toFixed(1) + '%p', '기본 목표 3%p 이내'],
    ['블리-클래스', data.bleed_count, '검토 대기'],
  ] as const;
  const actionItems = (data.action_items ?? []).filter(item => Object.hasOwn(actions, item.kind));

  return <>
    <h1>대시보드</h1>
    {!!actionItems.length && <section>
      <h2>지금 해야 할 일</h2>
      <div className="action-grid">{actionItems.map(item => {
        const action = actions[item.kind];
        return <article key={item.kind} className="action-card" style={{ '--action-color': action.color } as CSSProperties}>
          <div className="card-caption"><h3>{action.title}</h3><strong>{item.count}</strong></div>
          <p>{item.description ?? action.description}</p>
          <Link className="button-link" to={action.link}>처리하기 &gt;</Link>
        </article>;
      })}</div>
    </section>}
    <section>
      <h2>파이프라인 현황</h2>
      <div className="kpi-grid">{kpis.map(([label, value, note]) => <div className="kpi-card" key={label}>
        <div>{label}</div><strong>{value?.toLocaleString('ko-KR') ?? '—'}</strong><small>{note}</small>
      </div>)}</div>
    </section>
    <section>
      <h2>최근 작업 이력</h2>
      <Panel title="">
        <table className="data-table">
          <thead><tr>{['시각', '단계', '내용', '처리자', '결과'].map(label => <th key={label}>{label}</th>)}</tr></thead>
          <tbody>{(data.recent_events ?? []).slice(0, 10).map((event, i) => <tr key={i}>
            <td>{shortDate(event.occurred_at)}</td><td>{event.stage ?? '—'}</td>
            <td>{event.description}</td><td>{event.actor ?? '—'}</td><td><StatusBadge status={event.status} /></td>
          </tr>)}</tbody>
        </table>
        {!data.recent_events?.length && <p>최근 작업 이력이 없습니다.</p>}
      </Panel>
    </section>
  </>;
}
