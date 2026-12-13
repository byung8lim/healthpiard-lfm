import { useEffect, useState } from 'react';
import { useParams, Link } from 'react-router-dom';
import Panel from '../components/common/Panel';
import LoadingSpinner from '../components/common/LoadingSpinner';
import ErrorMessage from '../components/common/ErrorMessage';
import { snapshotsApi } from '../api/snapshots';

export default function SnapshotDetail() {
  const { id } = useParams<{id:string}>();
  const [data, setData] = useState<any>(null);
  const [err, setErr] = useState('');
  useEffect(()=>{ if(id) snapshotsApi.get(id).then((d:any)=>setData(d)).catch((e:Error)=>setErr(e.message)); },[id]);
  if (err) return <ErrorMessage message={err} />;
  if (!data) return <LoadingSpinner />;

  const splits = data.split_summary ?? {};
  return (
    <>
      <div style={{display:'flex',gap:12,alignItems:'center',marginBottom:16}}>
        <Link to="/snapshots">← 목록</Link>
        <h1 style={{margin:0}}>스냅샷 상세</h1>
      </div>
      {splits.train !== undefined && (
        <Panel title="TRAIN / VAL / TEST 비율" style={{marginBottom:16}}>
          <div style={{display:'flex',gap:24,fontSize:16}}>
            <span>TRAIN: <strong>{splits.train ?? '—'}</strong></span>
            <span>VAL: <strong>{splits.val ?? '—'}</strong></span>
            <span>TEST: <strong>{splits.test ?? '—'}</strong></span>
          </div>
        </Panel>
      )}
      <Panel title="상세 정보">
        <table style={{fontSize:14,borderCollapse:'collapse'}}>
          {Object.entries(data).filter(([k])=>k!=='split_summary').map(([k,v]:any)=>(
            <tr key={k} style={{borderBottom:'1px solid #e1e6ef'}}>
              <td style={{padding:'6px 12px',color:'#64748b'}}>{k}</td>
              <td style={{padding:'6px 12px',fontFamily:'monospace',fontSize:12}}>{JSON.stringify(v)}</td>
            </tr>
          ))}
        </table>
      </Panel>
    </>
  );
}
