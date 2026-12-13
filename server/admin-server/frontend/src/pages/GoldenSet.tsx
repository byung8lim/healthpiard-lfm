import { useEffect, useState } from 'react';
import { Link } from 'react-router-dom';
import Panel from '../components/common/Panel';
import LoadingSpinner from '../components/common/LoadingSpinner';
import ErrorMessage from '../components/common/ErrorMessage';
import { goldenApi } from '../api/golden';

export default function GoldenSetList() {
  const [items, setItems] = useState<any[]>([]);
  const [err, setErr] = useState('');
  const [loading, setLoading] = useState(true);
  useEffect(()=>{ goldenApi.list().then((d:any)=>{ setItems(Array.isArray(d)?d:d?.items??[]); setLoading(false); }).catch((e:Error)=>{ setErr(e.message); setLoading(false); }); },[]);
  if (loading) return <LoadingSpinner />;
  if (err) return <ErrorMessage message={err} />;
  return (
    <>
      <div style={{display:'flex',justifyContent:'space-between',alignItems:'center',marginBottom:16}}>
        <h1 style={{margin:0}}>Golden Set 버전 목록</h1>
        <Link to="/golden/new"><button>+ 생성</button></Link>
      </div>
      <Panel title="">
        <table style={{width:'100%',borderCollapse:'collapse',fontSize:14}}>
          <thead><tr style={{background:'#f8fafc'}}>
            <th style={{textAlign:'left',padding:'8px 12px'}}>버전 ID</th>
            <th style={{textAlign:'left',padding:'8px 12px'}}>클래스 수</th>
            <th style={{textAlign:'left',padding:'8px 12px'}}>이미지 수</th>
            <th style={{textAlign:'left',padding:'8px 12px'}}>상태</th>
          </tr></thead>
          <tbody>
            {items.map((g:any,i:number)=>(
              <tr key={i} style={{borderTop:'1px solid #e1e6ef'}}>
                <td style={{padding:'8px 12px',fontFamily:'monospace',fontSize:12}}>{g.golden_version_id?.slice(0,8) ?? g.version_id?.slice(0,8)}…</td>
                <td style={{padding:'8px 12px'}}>{g.class_count ?? '—'}</td>
                <td style={{padding:'8px 12px'}}>{g.image_count ?? '—'}</td>
                <td style={{padding:'8px 12px'}}>{g.state ?? '—'}</td>
              </tr>
            ))}
          </tbody>
        </table>
        {items.length === 0 && <p style={{color:'#64748b',padding:12}}>Golden Set이 없습니다.</p>}
      </Panel>
    </>
  );
}
