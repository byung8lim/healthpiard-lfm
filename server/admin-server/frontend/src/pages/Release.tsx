import { useEffect, useState } from 'react';
import { Link } from 'react-router-dom';
import Panel from '../components/common/Panel';
import LoadingSpinner from '../components/common/LoadingSpinner';
import ErrorMessage from '../components/common/ErrorMessage';
import { releaseApi } from '../api/release';

export default function ReleaseList() {
  const [items, setItems] = useState<any[]>([]);
  const [err, setErr] = useState('');
  const [loading, setLoading] = useState(true);
  useEffect(()=>{ releaseApi.list().then((d:any)=>{ setItems(Array.isArray(d)?d:d?.items??[]); setLoading(false); }).catch((e:Error)=>{ setErr(e.message); setLoading(false); }); },[]);
  if (loading) return <LoadingSpinner />;
  if (err) return <ErrorMessage message={err} />;
  return (
    <>
      <div style={{display:'flex',justifyContent:'space-between',alignItems:'center',marginBottom:16}}>
        <h1 style={{margin:0}}>릴리스 목록</h1>
        <Link to="/releases/build"><button>+ 릴리스 빌드</button></Link>
      </div>
      <Panel title="">
        <table style={{width:'100%',borderCollapse:'collapse',fontSize:14}}>
          <thead><tr style={{background:'#f8fafc'}}>
            <th style={{textAlign:'left',padding:'8px 12px'}}>릴리스 ID</th>
            <th style={{textAlign:'left',padding:'8px 12px'}}>상태</th>
            <th style={{textAlign:'left',padding:'8px 12px'}}>클래스 수</th>
            <th style={{textAlign:'left',padding:'8px 12px'}}>생성일</th>
            <th style={{padding:'8px 12px'}}></th>
          </tr></thead>
          <tbody>
            {items.map((r:any,i:number)=>(
              <tr key={i} style={{borderTop:'1px solid #e1e6ef'}}>
                <td style={{padding:'8px 12px',fontFamily:'monospace',fontSize:12}}>{r.release_id?.slice(0,8)}…</td>
                <td style={{padding:'8px 12px'}}>{r.state ?? '—'}</td>
                <td style={{padding:'8px 12px'}}>{r.class_count ?? '—'}</td>
                <td style={{padding:'8px 12px',color:'#64748b'}}>{r.created_at?.slice(0,19) ?? '—'}</td>
                <td style={{padding:'8px 12px'}}><Link to={`/releases/${r.release_id}`}>상세</Link></td>
              </tr>
            ))}
          </tbody>
        </table>
        {items.length === 0 && <p style={{color:'#64748b',padding:12}}>릴리스가 없습니다.</p>}
      </Panel>
    </>
  );
}
