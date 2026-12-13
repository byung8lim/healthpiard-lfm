import { useEffect, useState } from 'react';
import { useParams, Link } from 'react-router-dom';
import Panel from '../components/common/Panel';
import LoadingSpinner from '../components/common/LoadingSpinner';
import ErrorMessage from '../components/common/ErrorMessage';
import { cycleApi } from '../api/cycle';

export default function CycleDetail() {
  const { id } = useParams<{id:string}>();
  const [data, setData] = useState<any>(null);
  const [err, setErr] = useState('');
  const [msg, setMsg] = useState('');
  useEffect(()=>{ if(id) cycleApi.get(id).then((d:any)=>setData(d)).catch((e:Error)=>setErr(e.message)); },[id]);

  async function action(fn: ()=>Promise<any>, label: string) {
    try { await fn(); setMsg(`${label} 요청이 처리됐습니다.`); setData((p:any)=>({...p})); }
    catch(e:any) { setErr(e.message); }
  }

  if (err) return <ErrorMessage message={err} />;
  if (!data) return <LoadingSpinner />;
  return (
    <>
      <div style={{display:'flex',gap:12,alignItems:'center',marginBottom:16}}>
        <Link to="/cycles">← 목록</Link>
        <h1 style={{margin:0}}>사이클 상세</h1>
        <span style={{padding:'4px 10px',borderRadius:12,background:'#f1f5f9',fontSize:13}}>{data.state}</span>
      </div>
      {msg && <div style={{background:'#f0fdf4',padding:'10px 14px',borderRadius:6,marginBottom:12,fontSize:14}}>{msg}</div>}
      <div style={{display:'flex',gap:8,marginBottom:16}}>
        <button onClick={()=>action(()=>cycleApi.pause(id!), 'Pause')}>일시정지</button>
        <button onClick={()=>action(()=>cycleApi.resume(id!), 'Resume')}>재개</button>
        <button onClick={()=>action(()=>cycleApi.abort(id!), 'Abort')} style={{background:'#dc2626'}}>중단</button>
      </div>
      <Panel title="사이클 정보">
        <table style={{fontSize:14,borderCollapse:'collapse'}}>
          {Object.entries(data).map(([k,v]:any)=>(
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
