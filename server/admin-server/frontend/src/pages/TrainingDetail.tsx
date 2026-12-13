import { useEffect, useState } from 'react';
import { useParams, Link } from 'react-router-dom';
import Panel from '../components/common/Panel';
import LoadingSpinner from '../components/common/LoadingSpinner';
import ErrorMessage from '../components/common/ErrorMessage';
import { trainingApi } from '../api/training';

export default function TrainingDetail() {
  const { id } = useParams<{id:string}>();
  const [data, setData] = useState<any>(null);
  const [err, setErr] = useState('');
  useEffect(()=>{ if(id) trainingApi.get(id).then((d:any)=>setData(d)).catch((e:Error)=>setErr(e.message)); },[id]);
  if (err) return <ErrorMessage message={err} />;
  if (!data) return <LoadingSpinner />;

  const epochs = data.epoch_logs ?? [];
  return (
    <>
      <div style={{display:'flex',gap:12,alignItems:'center',marginBottom:16}}>
        <Link to="/training">← 목록</Link>
        <h1 style={{margin:0}}>학습 상세</h1>
        <span style={{padding:'4px 10px',borderRadius:12,background:data.status==='succeeded'?'#dcfce7':data.status==='failed'?'#fee2e2':'#fef9c3',fontSize:13}}>{data.status ?? data.state}</span>
      </div>
      <Panel title="기본 정보" style={{marginBottom:16}}>
        <table style={{fontSize:14,borderCollapse:'collapse'}}>
          {['run_id','snapshot_id','phase_plan','trigger_reason','created_at','finished_at'].map(k=>(
            <tr key={k} style={{borderBottom:'1px solid #e1e6ef'}}>
              <td style={{padding:'6px 12px',color:'#64748b'}}>{k}</td>
              <td style={{padding:'6px 12px',fontFamily:'monospace',fontSize:12}}>{data[k] ?? '—'}</td>
            </tr>
          ))}
        </table>
      </Panel>
      {epochs.length > 0 && (
        <Panel title="Epoch 로그">
          <table style={{width:'100%',borderCollapse:'collapse',fontSize:13}}>
            <thead><tr style={{background:'#f8fafc'}}>
              <th style={{textAlign:'left',padding:'6px 10px'}}>Epoch</th>
              <th style={{textAlign:'left',padding:'6px 10px'}}>loss</th>
              <th style={{textAlign:'left',padding:'6px 10px'}}>accuracy</th>
              <th style={{textAlign:'left',padding:'6px 10px'}}>val_accuracy</th>
            </tr></thead>
            <tbody>
              {epochs.map((e:any,i:number)=>(
                <tr key={i} style={{borderTop:'1px solid #e1e6ef'}}>
                  <td style={{padding:'6px 10px'}}>{e.epoch}</td>
                  <td style={{padding:'6px 10px'}}>{e.loss?.toFixed(4) ?? '—'}</td>
                  <td style={{padding:'6px 10px'}}>{e.accuracy?.toFixed(4) ?? '—'}</td>
                  <td style={{padding:'6px 10px'}}>{e.val_accuracy?.toFixed(4) ?? '—'}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </Panel>
      )}
      {data.error_log && (
        <Panel title="에러 로그">
          <pre style={{background:'#fff0f0',padding:12,borderRadius:6,fontSize:12,overflow:'auto'}}>{data.error_log}</pre>
        </Panel>
      )}
    </>
  );
}
