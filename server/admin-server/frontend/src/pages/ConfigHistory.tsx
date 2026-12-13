import { useEffect, useState } from 'react';
import { Link } from 'react-router-dom';
import Panel from '../components/common/Panel';
import LoadingSpinner from '../components/common/LoadingSpinner';
import ErrorMessage from '../components/common/ErrorMessage';
import { configApi } from '../api/config';

export default function ConfigHistory() {
  const [items, setItems] = useState<any[]>([]);
  const [err, setErr] = useState('');
  const [loading, setLoading] = useState(true);
  useEffect(()=>{
    configApi.history('release').then((d:any)=>{ setItems(Array.isArray(d)?d:d?.items??[]); setLoading(false); }).catch((e:Error)=>{ setErr(e.message); setLoading(false); });
  },[]);
  if (loading) return <LoadingSpinner />;
  if (err) return <ErrorMessage message={err} />;
  return (
    <>
      <div style={{display:'flex',gap:12,alignItems:'center',marginBottom:16}}>
        <Link to="/config">← 운영 설정</Link>
        <h1 style={{margin:0}}>설정 변경 이력</h1>
      </div>
      <Panel title="">
        {items.length > 0 ? (
          <table style={{width:'100%',borderCollapse:'collapse',fontSize:14}}>
            <thead><tr style={{background:'#f8fafc'}}>
              <th style={{textAlign:'left',padding:'8px 12px'}}>버전</th>
              <th style={{textAlign:'left',padding:'8px 12px'}}>발행일</th>
              <th style={{textAlign:'left',padding:'8px 12px'}}>주요 변경</th>
            </tr></thead>
            <tbody>
              {items.map((r:any,i:number)=>(
                <tr key={i} style={{borderTop:'1px solid #e1e6ef'}}>
                  <td style={{padding:'8px 12px',fontFamily:'monospace',fontSize:12}}>v{r.version_no ?? i+1}</td>
                  <td style={{padding:'8px 12px',color:'#64748b'}}>{r.published_at?.slice(0,19) ?? '—'}</td>
                  <td style={{padding:'8px 12px',fontSize:12}}><pre style={{margin:0}}>{JSON.stringify(r.values,null,1)}</pre></td>
                </tr>
              ))}
            </tbody>
          </table>
        ) : <p style={{color:'#64748b',padding:12}}>변경 이력이 없습니다.</p>}
      </Panel>
    </>
  );
}
