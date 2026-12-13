import { useEffect, useState } from 'react';
import { Link } from 'react-router-dom';
import Panel from '../components/common/Panel';
import LoadingSpinner from '../components/common/LoadingSpinner';
import ErrorMessage from '../components/common/ErrorMessage';
import { evaluationsApi } from '../api/evaluations';

export default function EvaluationList() {
  const [items, setItems] = useState<any[]>([]);
  const [err, setErr] = useState('');
  const [loading, setLoading] = useState(true);
  useEffect(()=>{ evaluationsApi.list().then((d:any)=>{ setItems(Array.isArray(d)?d:d?.items??[]); setLoading(false); }).catch((e:Error)=>{ setErr(e.message); setLoading(false); }); },[]);
  if (loading) return <LoadingSpinner />;
  if (err) return <ErrorMessage message={err} />;
  return (
    <>
      <h1 style={{marginTop:0}}>평가 결과 목록</h1>
      <Panel title="">
        <table style={{width:'100%',borderCollapse:'collapse',fontSize:14}}>
          <thead><tr style={{background:'#f8fafc'}}>
            <th style={{textAlign:'left',padding:'8px 12px'}}>평가 ID</th>
            <th style={{textAlign:'left',padding:'8px 12px'}}>모델 F1</th>
            <th style={{textAlign:'left',padding:'8px 12px'}}>TFLite F1</th>
            <th style={{textAlign:'left',padding:'8px 12px'}}>상태</th>
            <th style={{padding:'8px 12px'}}></th>
          </tr></thead>
          <tbody>
            {items.map((e:any,i:number)=>(
              <tr key={i} style={{borderTop:'1px solid #e1e6ef'}}>
                <td style={{padding:'8px 12px',fontFamily:'monospace',fontSize:12}}>{e.evaluation_id?.slice(0,8)}…</td>
                <td style={{padding:'8px 12px'}}>{e.model_f1?.toFixed(4) ?? '—'}</td>
                <td style={{padding:'8px 12px'}}>{e.tflite_f1?.toFixed(4) ?? '—'}</td>
                <td style={{padding:'8px 12px'}}>{e.state ?? '—'}</td>
                <td style={{padding:'8px 12px',display:'flex',gap:8}}>
                  <Link to={`/evaluations/${e.evaluation_id}/matrix`}>혼동행렬</Link>
                  <Link to={`/evaluations/${e.evaluation_id}/bleed`}>Bleed</Link>
                </td>
              </tr>
            ))}
          </tbody>
        </table>
        {items.length === 0 && <p style={{color:'#64748b',padding:12}}>평가 결과가 없습니다.</p>}
      </Panel>
    </>
  );
}
