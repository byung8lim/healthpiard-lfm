import { useEffect, useState } from 'react';
import Panel from '../components/common/Panel';
import LoadingSpinner from '../components/common/LoadingSpinner';
import ErrorMessage from '../components/common/ErrorMessage';
import { operatorsApi } from '../api/operators';

export default function RoleList() {
  const [items, setItems] = useState<any[]>([]);
  const [err, setErr] = useState('');
  const [loading, setLoading] = useState(true);
  useEffect(()=>{ operatorsApi.roles().then((d:any)=>{ setItems(Array.isArray(d)?d:d?.items??[]); setLoading(false); }).catch((e:Error)=>{ setErr(e.message); setLoading(false); }); },[]);
  if (loading) return <LoadingSpinner />;
  if (err) return <ErrorMessage message={err} />;
  return (
    <>
      <h1 style={{marginTop:0}}>역할 목록</h1>
      <Panel title="">
        {items.length > 0 ? (
          <table style={{width:'100%',borderCollapse:'collapse',fontSize:14}}>
            <thead><tr style={{background:'#f8fafc'}}>
              <th style={{textAlign:'left',padding:'8px 12px'}}>역할명</th>
              <th style={{textAlign:'left',padding:'8px 12px'}}>권한</th>
            </tr></thead>
            <tbody>
              {items.map((r:any,i:number)=>(
                <tr key={i} style={{borderTop:'1px solid #e1e6ef'}}>
                  <td style={{padding:'8px 12px',fontWeight:600}}>{r.role_name ?? r.name ?? '—'}</td>
                  <td style={{padding:'8px 12px',fontSize:12,color:'#64748b'}}>{Array.isArray(r.capabilities)?r.capabilities.join(', '):JSON.stringify(r.capabilities)}</td>
                </tr>
              ))}
            </tbody>
          </table>
        ) : <p style={{color:'#64748b',padding:12}}>역할이 없습니다.</p>}
      </Panel>
    </>
  );
}
