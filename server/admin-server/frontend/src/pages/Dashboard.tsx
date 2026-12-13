import { useEffect, useState } from 'react';
import Panel from '../components/common/Panel';
import LoadingSpinner from '../components/common/LoadingSpinner';
import ErrorMessage from '../components/common/ErrorMessage';
import { operatorsApi } from '../api/operators';

interface Summary {
  active_class_count?: number;
  latest_model_accuracy?: number;
  latest_release?: { version?: string; state?: string };
  pipeline_steps?: { name: string; status: string; started_at?: string }[];
  recent_events?: { occurred_at: string; description: string }[];
}

export default function Dashboard() {
  const [data, setData] = useState<Summary | null>(null);
  const [err, setErr] = useState('');
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    operatorsApi.dashboard()
      .then((d: unknown) => { setData(d as Summary); setLoading(false); })
      .catch((e: Error) => { setErr(e.message); setLoading(false); });
  }, []);

  if (loading) return <LoadingSpinner />;
  if (err) return <ErrorMessage message={`대시보드 로드 실패: ${err}`} />;
  if (!data) return null;

  return (
    <>
      <h1 style={{marginTop:0}}>대시보드</h1>
      <div className="grid" style={{marginBottom:24}}>
        <Panel title="활성 클래스">
          <strong style={{fontSize:32}}>{data.active_class_count ?? '—'}</strong> 개
        </Panel>
        <Panel title="최신 모델 정확도">
          <strong style={{fontSize:32}}>{data.latest_model_accuracy != null ? (data.latest_model_accuracy * 100).toFixed(1) + '%' : '—'}</strong>
        </Panel>
        <Panel title="릴리스 상태">
          <strong style={{fontSize:18}}>{data.latest_release?.version ?? '—'}</strong>
          <p style={{color:'#64748b',margin:'4px 0 0'}}>{data.latest_release?.state ?? ''}</p>
        </Panel>
      </div>

      <Panel title="학습 파이프라인 현황">
        {data.pipeline_steps?.length ? (
          <table style={{width:'100%',borderCollapse:'collapse',fontSize:14}}>
            <thead><tr style={{background:'#f8fafc'}}>
              <th style={{textAlign:'left',padding:'8px 12px'}}>단계</th>
              <th style={{textAlign:'left',padding:'8px 12px'}}>상태</th>
              <th style={{textAlign:'left',padding:'8px 12px'}}>시작</th>
            </tr></thead>
            <tbody>
              {data.pipeline_steps.map((s,i) => (
                <tr key={i} style={{borderTop:'1px solid #e1e6ef'}}>
                  <td style={{padding:'8px 12px'}}>{s.name}</td>
                  <td style={{padding:'8px 12px'}}>{s.status}</td>
                  <td style={{padding:'8px 12px',color:'#64748b'}}>{s.started_at ?? '—'}</td>
                </tr>
              ))}
            </tbody>
          </table>
        ) : <p style={{color:'#64748b'}}>진행 중인 파이프라인이 없습니다.</p>}
      </Panel>

      <Panel title="최근 이벤트" style={{marginTop:16}}>
        {data.recent_events?.length ? (
          <ul style={{listStyle:'none',padding:0,margin:0,fontSize:14}}>
            {data.recent_events.map((e,i) => (
              <li key={i} style={{borderBottom:'1px solid #e1e6ef',padding:'8px 0',display:'flex',gap:16}}>
                <span style={{color:'#64748b',whiteSpace:'nowrap'}}>{e.occurred_at}</span>
                <span>{e.description}</span>
              </li>
            ))}
          </ul>
        ) : <p style={{color:'#64748b'}}>최근 이벤트가 없습니다.</p>}
      </Panel>
    </>
  );
}
