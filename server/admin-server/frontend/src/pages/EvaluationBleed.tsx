import { useEffect, useState } from 'react';
import { useParams, Link } from 'react-router-dom';
import Panel from '../components/common/Panel';
import LoadingSpinner from '../components/common/LoadingSpinner';
import ErrorMessage from '../components/common/ErrorMessage';
import { evaluationsApi } from '../api/evaluations';

export default function EvaluationBleed() {
  const { id } = useParams<{id:string}>();
  const [items, setItems] = useState<any[]>([]);
  const [err, setErr] = useState('');
  useEffect(()=>{ if(id) evaluationsApi.bleedClasses(id).then((d:any)=>setItems(Array.isArray(d)?d:d?.items??[])).catch((e:Error)=>setErr(e.message)); },[id]);
  if (err) return <ErrorMessage message={err} />;
  if (!items.length && !err) return <LoadingSpinner />;
  return (
    <>
      <div style={{display:'flex',gap:12,alignItems:'center',marginBottom:16}}>
        <Link to={`/evaluations/${id}/matrix`}>← 혼동행렬</Link>
        <h1 style={{margin:0}}>Bleed-Class 탐지</h1>
      </div>
      <Panel title="">
        {items.length > 0 ? (
          <table style={{width:'100%',borderCollapse:'collapse',fontSize:14}}>
            <thead><tr style={{background:'#fff0f0'}}>
              <th style={{textAlign:'left',padding:'8px 12px'}}>클래스</th>
              <th style={{textAlign:'left',padding:'8px 12px'}}>간섭 클래스 수</th>
              <th style={{textAlign:'left',padding:'8px 12px'}}>최대 간섭률</th>
              <th style={{textAlign:'left',padding:'8px 12px'}}>릴리스 제외</th>
            </tr></thead>
            <tbody>
              {items.map((r:any,i:number)=>(
                <tr key={i} style={{borderTop:'1px solid #fca5a5',background:r.excluded?'#fff7f7':'white'}}>
                  <td style={{padding:'8px 12px',fontWeight:600}}>{r.label ?? r.class_id?.slice(0,8)}</td>
                  <td style={{padding:'8px 12px'}}>{r.affected_count ?? '—'}</td>
                  <td style={{padding:'8px 12px',color:'#dc2626'}}>{r.max_bleed_rate != null ? (r.max_bleed_rate*100).toFixed(1)+'%' : '—'}</td>
                  <td style={{padding:'8px 12px'}}>{r.excluded ? '⛔ 제외' : '—'}</td>
                </tr>
              ))}
            </tbody>
          </table>
        ) : <p style={{color:'#64748b',padding:12}}>탐지된 Bleed-Class가 없습니다.</p>}
      </Panel>
    </>
  );
}
