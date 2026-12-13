import { useEffect, useState } from 'react';
import { useParams, Link } from 'react-router-dom';
import Panel from '../components/common/Panel';
import LoadingSpinner from '../components/common/LoadingSpinner';
import ErrorMessage from '../components/common/ErrorMessage';
import { isolationApi } from '../api/isolation';

export default function IsolationDetail() {
  const { id } = useParams<{id:string}>();
  const [data, setData] = useState<any>(null);
  const [err, setErr] = useState('');
  useEffect(()=>{ if(id) isolationApi.get(id).then((d:any)=>setData(d)).catch((e:Error)=>setErr(e.message)); },[id]);
  if (err) return <ErrorMessage message={err} />;
  if (!data) return <LoadingSpinner />;
  return (
    <>
      <div style={{display:'flex',gap:12,alignItems:'center',marginBottom:16}}>
        <Link to="/isolation">← 목록</Link>
        <h1 style={{margin:0}}>격리 이미지 상세</h1>
      </div>
      <Panel title="격리 정보">
        <table style={{fontSize:14,borderCollapse:'collapse'}}>
          {Object.entries(data).filter(([k])=>k!=='pixel_data').map(([k,v]:any)=>(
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
