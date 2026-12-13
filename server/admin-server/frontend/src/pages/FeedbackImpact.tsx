import { useEffect, useState } from 'react';
import { Link } from 'react-router-dom';
import Panel from '../components/common/Panel';
import LoadingSpinner from '../components/common/LoadingSpinner';
import ErrorMessage from '../components/common/ErrorMessage';
import { feedbackApi } from '../api/field_feedback';

export default function FeedbackImpact() {
  const [items, setItems] = useState<any[]>([]);
  const [err, setErr] = useState('');
  const [loading, setLoading] = useState(true);
  useEffect(()=>{ feedbackApi.impact().then((d:any)=>{ setItems(Array.isArray(d)?d:d?.items??[]); setLoading(false); }).catch((e:Error)=>{ setErr(e.message); setLoading(false); }); },[]);
  if (loading) return <LoadingSpinner />;
  if (err) return <ErrorMessage message={err} />;
  return (
    <>
      <div style={{display:'flex',gap:12,alignItems:'center',marginBottom:16}}>
        <Link to="/feedback">← 목록</Link>
        <h1 style={{margin:0}}>영향 분석 보고서</h1>
      </div>
      <Panel title="">
        {items.length > 0 ? (
          <table style={{width:'100%',borderCollapse:'collapse',fontSize:14}}>
            <thead><tr style={{background:'#f8fafc'}}>
              <th style={{textAlign:'left',padding:'8px 12px'}}>클래스</th>
              <th style={{textAlign:'left',padding:'8px 12px'}}>피드백 수</th>
              <th style={{textAlign:'left',padding:'8px 12px'}}>오예측율</th>
              <th style={{textAlign:'left',padding:'8px 12px'}}>영향 클래스</th>
            </tr></thead>
            <tbody>
              {items.map((r:any,i:number)=>(
                <tr key={i} style={{borderTop:'1px solid #e1e6ef'}}>
                  <td style={{padding:'8px 12px',fontWeight:600}}>{r.label ?? '—'}</td>
                  <td style={{padding:'8px 12px'}}>{r.feedback_count ?? '—'}</td>
                  <td style={{padding:'8px 12px',color:'#dc2626'}}>{r.wrong_rate != null ? (r.wrong_rate*100).toFixed(1)+'%' : '—'}</td>
                  <td style={{padding:'8px 12px',color:'#64748b'}}>{r.affected_classes?.join(', ') ?? '—'}</td>
                </tr>
              ))}
            </tbody>
          </table>
        ) : <p style={{color:'#64748b',padding:12}}>영향 분석 데이터가 없습니다.</p>}
      </Panel>
    </>
  );
}
