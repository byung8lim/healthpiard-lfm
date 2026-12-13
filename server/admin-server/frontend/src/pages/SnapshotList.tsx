import { useEffect, useState } from 'react';
import { Link } from 'react-router-dom';
import Panel from '../components/common/Panel';
import LoadingSpinner from '../components/common/LoadingSpinner';
import ErrorMessage from '../components/common/ErrorMessage';
import { snapshotsApi } from '../api/snapshots';

export default function SnapshotList() {
  const [items, setItems] = useState<any[]>([]);
  const [err, setErr] = useState('');
  const [loading, setLoading] = useState(true);
  useEffect(()=>{ snapshotsApi.list().then((d:any)=>{ setItems(Array.isArray(d)?d:d?.items??[]); setLoading(false); }).catch((e:Error)=>{ setErr(e.message); setLoading(false); }); },[]);
  if (loading) return <LoadingSpinner />;
  if (err) return <ErrorMessage message={err} />;
  return (
    <>
      <div style={{display:'flex',justifyContent:'space-between',alignItems:'center',marginBottom:16}}>
        <h1 style={{margin:0}}>스냅샷 목록</h1>
        <Link to="/snapshots/new"><button>+ 스냅샷 생성</button></Link>
      </div>
      <Panel title="">
        <table style={{width:'100%',borderCollapse:'collapse',fontSize:14}}>
          <thead><tr style={{background:'#f8fafc'}}>
            <th style={{textAlign:'left',padding:'8px 12px'}}>스냅샷 ID</th>
            <th style={{textAlign:'left',padding:'8px 12px'}}>상태</th>
            <th style={{textAlign:'left',padding:'8px 12px'}}>이미지 수</th>
            <th style={{textAlign:'left',padding:'8px 12px'}}>생성일</th>
            <th style={{padding:'8px 12px'}}></th>
          </tr></thead>
          <tbody>
            {items.map((s:any,i:number)=>(
              <tr key={i} style={{borderTop:'1px solid #e1e6ef'}}>
                <td style={{padding:'8px 12px',fontFamily:'monospace',fontSize:12}}>{s.snapshot_id?.slice(0,8)}…</td>
                <td style={{padding:'8px 12px'}}>{s.state ?? '—'}</td>
                <td style={{padding:'8px 12px'}}>{s.item_count ?? '—'}</td>
                <td style={{padding:'8px 12px',color:'#64748b'}}>{s.created_at?.slice(0,19) ?? '—'}</td>
                <td style={{padding:'8px 12px'}}><Link to={`/snapshots/${s.snapshot_id}`}>상세</Link></td>
              </tr>
            ))}
          </tbody>
        </table>
        {items.length === 0 && <p style={{color:'#64748b',padding:12}}>스냅샷이 없습니다.</p>}
      </Panel>
    </>
  );
}
