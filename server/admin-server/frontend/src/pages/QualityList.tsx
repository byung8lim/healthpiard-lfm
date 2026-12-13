import { useEffect, useState } from 'react';
import Panel from '../components/common/Panel';
import LoadingSpinner from '../components/common/LoadingSpinner';
import ErrorMessage from '../components/common/ErrorMessage';
import { imagesApi } from '../api/images';

export default function QualityList() {
  const [items, setItems] = useState<any[]>([]);
  const [err, setErr] = useState('');
  const [loading, setLoading] = useState(true);
  useEffect(()=>{ imagesApi.qualityList().then((d:any)=>{ setItems(Array.isArray(d)?d:d?.items??[]); setLoading(false); }).catch((e:Error)=>{ setErr(e.message); setLoading(false); }); },[]);
  if (loading) return <LoadingSpinner />;
  if (err) return <ErrorMessage message={err} />;
  return (
    <>
      <h1 style={{marginTop:0}}>품질 검정 목록</h1>
      <Panel title="">
        <table style={{width:'100%',borderCollapse:'collapse',fontSize:14}}>
          <thead><tr style={{background:'#f8fafc'}}>
            <th style={{textAlign:'left',padding:'8px 12px'}}>이미지 ID</th>
            <th style={{textAlign:'left',padding:'8px 12px'}}>클래스</th>
            <th style={{textAlign:'left',padding:'8px 12px'}}>노이즈 점수</th>
            <th style={{textAlign:'left',padding:'8px 12px'}}>상태</th>
          </tr></thead>
          <tbody>
            {items.map((r:any,i:number)=>(
              <tr key={i} style={{borderTop:'1px solid #e1e6ef'}}>
                <td style={{padding:'8px 12px',fontFamily:'monospace',fontSize:12}}>{r.image_id?.slice(0,8)}…</td>
                <td style={{padding:'8px 12px'}}>{r.label ?? '—'}</td>
                <td style={{padding:'8px 12px'}}>{r.noise_score?.toFixed(3) ?? '—'}</td>
                <td style={{padding:'8px 12px'}}>{r.state ?? '—'}</td>
              </tr>
            ))}
          </tbody>
        </table>
        {items.length === 0 && <p style={{color:'#64748b',padding:12}}>품질 검정 항목이 없습니다.</p>}
      </Panel>
    </>
  );
}
