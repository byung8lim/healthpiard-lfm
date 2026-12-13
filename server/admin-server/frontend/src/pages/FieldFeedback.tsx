import { useEffect, useState } from 'react';
import { Link } from 'react-router-dom';
import Panel from '../components/common/Panel';
import LoadingSpinner from '../components/common/LoadingSpinner';
import ErrorMessage from '../components/common/ErrorMessage';
import { feedbackApi } from '../api/field_feedback';

export default function FieldFeedbackList() {
  const [items, setItems] = useState<any[]>([]);
  const [err, setErr] = useState('');
  const [loading, setLoading] = useState(true);
  useEffect(()=>{ feedbackApi.list().then((d:any)=>{ setItems(Array.isArray(d)?d:d?.items??[]); setLoading(false); }).catch((e:Error)=>{ setErr(e.message); setLoading(false); }); },[]);
  if (loading) return <LoadingSpinner />;
  if (err) return <ErrorMessage message={err} />;
  return (
    <>
      <div style={{display:'flex',justifyContent:'space-between',alignItems:'center',marginBottom:16}}>
        <h1 style={{margin:0}}>현장 피드백 목록</h1>
        <Link to="/feedback/impact">영향 분석 보고서 →</Link>
      </div>
      <Panel title="">
        <table style={{width:'100%',borderCollapse:'collapse',fontSize:14}}>
          <thead><tr style={{background:'#f8fafc'}}>
            <th style={{textAlign:'left',padding:'8px 12px'}}>ID</th>
            <th style={{textAlign:'left',padding:'8px 12px'}}>클래스</th>
            <th style={{textAlign:'left',padding:'8px 12px'}}>상태</th>
            <th style={{textAlign:'left',padding:'8px 12px'}}>수집일</th>
            <th style={{padding:'8px 12px'}}></th>
          </tr></thead>
          <tbody>
            {items.map((r:any,i:number)=>(
              <tr key={i} style={{borderTop:'1px solid #e1e6ef'}}>
                <td style={{padding:'8px 12px',fontFamily:'monospace',fontSize:12}}>{r.feedback_id?.slice(0,8)}…</td>
                <td style={{padding:'8px 12px'}}>{r.predicted_label ?? r.label ?? '—'}</td>
                <td style={{padding:'8px 12px'}}>{r.state ?? '—'}</td>
                <td style={{padding:'8px 12px',color:'#64748b'}}>{r.created_at?.slice(0,19) ?? '—'}</td>
                <td style={{padding:'8px 12px'}}><Link to={`/feedback/${r.feedback_id}/verify`}>검증</Link></td>
              </tr>
            ))}
          </tbody>
        </table>
        {items.length === 0 && <p style={{color:'#64748b',padding:12}}>피드백이 없습니다.</p>}
      </Panel>
    </>
  );
}
