import { useEffect, useState } from 'react';
import { Link } from 'react-router-dom';
import Panel from '../components/common/Panel';
import LoadingSpinner from '../components/common/LoadingSpinner';
import ErrorMessage from '../components/common/ErrorMessage';
import { operatorsApi } from '../api/operators';

export default function OperatorList() {
  const [items, setItems] = useState<any[]>([]);
  const [err, setErr] = useState('');
  const [loading, setLoading] = useState(true);
  useEffect(()=>{ operatorsApi.list().then((d:any)=>{ setItems(Array.isArray(d)?d:d?.items??[]); setLoading(false); }).catch((e:Error)=>{ setErr(e.message); setLoading(false); }); },[]);
  if (loading) return <LoadingSpinner />;
  if (err) return <ErrorMessage message={err} />;
  return (
    <>
      <div style={{display:'flex',justifyContent:'space-between',alignItems:'center',marginBottom:16}}>
        <h1 style={{margin:0}}>운영자 목록</h1>
        <Link to="/operators/new"><button>+ 운영자 등록</button></Link>
      </div>
      <Panel title="">
        <table style={{width:'100%',borderCollapse:'collapse',fontSize:14}}>
          <thead><tr style={{background:'#f8fafc'}}>
            <th style={{textAlign:'left',padding:'8px 12px'}}>이름</th>
            <th style={{textAlign:'left',padding:'8px 12px'}}>이메일</th>
            <th style={{textAlign:'left',padding:'8px 12px'}}>역할</th>
            <th style={{padding:'8px 12px'}}></th>
          </tr></thead>
          <tbody>
            {items.map((o:any,i:number)=>(
              <tr key={i} style={{borderTop:'1px solid #e1e6ef'}}>
                <td style={{padding:'8px 12px'}}>{o.display_name ?? o.name ?? '—'}</td>
                <td style={{padding:'8px 12px'}}>{o.email ?? '—'}</td>
                <td style={{padding:'8px 12px'}}>{o.role ?? '—'}</td>
                <td style={{padding:'8px 12px'}}><Link to={`/operators/${o.operator_id}`}>상세</Link></td>
              </tr>
            ))}
          </tbody>
        </table>
        {items.length === 0 && <p style={{color:'#64748b',padding:12}}>운영자가 없습니다.</p>}
      </Panel>
    </>
  );
}
