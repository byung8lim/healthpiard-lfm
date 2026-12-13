import { useEffect, useState } from 'react';
import { Link } from 'react-router-dom';
import Panel from '../components/common/Panel';
import LoadingSpinner from '../components/common/LoadingSpinner';
import ErrorMessage from '../components/common/ErrorMessage';
import { classesApi } from '../api/classes';

export default function ClassList() {
  const [items, setItems] = useState<unknown[]>([]);
  const [err, setErr] = useState('');
  const [loading, setLoading] = useState(true);
  useEffect(() => { classesApi.list().then((d:unknown)=>{ setItems(Array.isArray(d)?d:[]); setLoading(false); }).catch((e:Error)=>{ setErr(e.message); setLoading(false); }); }, []);
  if (loading) return <LoadingSpinner />;
  if (err) return <ErrorMessage message={err} />;
  return (
    <>
      <div style={{display:'flex',justifyContent:'space-between',alignItems:'center',marginBottom:16}}>
        <h1 style={{margin:0}}>클래스 목록</h1>
        <Link to="/classes/new"><button>+ 클래스 등록</button></Link>
      </div>
      <Panel title="">
        <table style={{width:'100%',borderCollapse:'collapse',fontSize:14}}>
          <thead><tr style={{background:'#f8fafc'}}>
            <th style={{textAlign:'left',padding:'8px 12px'}}>클래스 ID</th>
            <th style={{textAlign:'left',padding:'8px 12px'}}>표시명</th>
            <th style={{textAlign:'left',padding:'8px 12px'}}>상태</th>
            <th style={{padding:'8px 12px'}}></th>
          </tr></thead>
          <tbody>
            {items.map((c:any,i:number)=>(
              <tr key={i} style={{borderTop:'1px solid #e1e6ef'}}>
                <td style={{padding:'8px 12px',fontFamily:'monospace',fontSize:12}}>{c.class_id?.slice(0,8)}…</td>
                <td style={{padding:'8px 12px'}}>{c.display_name ?? c.label ?? '—'}</td>
                <td style={{padding:'8px 12px'}}>{c.lifecycle_state ?? '—'}</td>
                <td style={{padding:'8px 12px'}}><Link to={`/classes/${c.class_id}`}>상세</Link></td>
              </tr>
            ))}
          </tbody>
        </table>
        {items.length === 0 && <p style={{color:'#64748b',padding:12}}>등록된 클래스가 없습니다.</p>}
      </Panel>
    </>
  );
}
