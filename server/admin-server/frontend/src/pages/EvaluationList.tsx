import { useEffect, useState } from 'react';
import { Link } from 'react-router-dom';
import Panel from '../components/common/Panel';
import LoadingSpinner from '../components/common/LoadingSpinner';
import ErrorMessage from '../components/common/ErrorMessage';
import Pagination from '../components/common/Pagination';
import { evaluationsApi } from '../api/evaluations';

function badge(val: string) {
  const v = val?.toLowerCase();
  const bg = v==='running'||v==='active'||v==='done'||v==='completed'?'#dcfce7': v==='failed'||v==='error'?'#fee2e2': v==='pending'||v==='queued'||v==='draft'?'#fef9c3':'#f1f5f9';
  const c = v==='running'||v==='active'||v==='done'||v==='completed'?'#166534': v==='failed'||v==='error'?'#991b1b': v==='pending'||v==='queued'||v==='draft'?'#854d0e':'#64748b';
  return <span style={{padding:'2px 8px',borderRadius:12,fontSize:12,background:bg,color:c}}>{val||'—'}</span>;
}

export default function EvaluationList() {
  const [items, setItems] = useState<any[]>([]);
  const [total, setTotal] = useState(0);
  const [page, setPage] = useState(1);
  const [pageSize, setPageSize] = useState(20);
  const [status, setStatus] = useState('');
  const [evalType, setEvalType] = useState('');
  const [err, setErr] = useState('');
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    setLoading(true); setErr('');
    const p: Record<string,string> = { page: String(page), page_size: String(pageSize) };
    if (status) p.status = status;
    if (evalType) p.evaluation_type = evalType;
    evaluationsApi.list(p).then((d: any) => {
      setItems(d?.items ?? []); setTotal(d?.total ?? 0); setLoading(false);
    }).catch((e: Error) => { setErr(e.message); setLoading(false); });
  }, [page, pageSize, status, evalType]);

  function changeStatus(v: string) { setStatus(v); setPage(1); }
  function changeType(v: string) { setEvalType(v); setPage(1); }

  if (loading) return <LoadingSpinner />;
  if (err) return <ErrorMessage message={err} />;
  return (
    <>
      <h1 style={{marginTop:0,marginBottom:16}}>평가 결과 목록</h1>
      <div style={{display:'flex',gap:12,marginBottom:12,flexWrap:'wrap'}}>
        <label style={{fontSize:13}}>상태:&nbsp;
          <select value={status} onChange={e=>changeStatus(e.target.value)} style={{padding:'4px 8px',borderRadius:4,border:'1px solid #d1d5db'}}>
            <option value="">전체</option>
            <option value="pending">pending</option>
            <option value="running">running</option>
            <option value="done">done</option>
            <option value="failed">failed</option>
          </select>
        </label>
        <label style={{fontSize:13}}>평가 유형:&nbsp;
          <select value={evalType} onChange={e=>changeType(e.target.value)} style={{padding:'4px 8px',borderRadius:4,border:'1px solid #d1d5db'}}>
            <option value="">전체</option>
            <option value="golden">golden</option>
            <option value="tflite">tflite</option>
          </select>
        </label>
      </div>
      <Panel title="">
        <table style={{width:'100%',borderCollapse:'collapse',fontSize:14}}>
          <thead><tr style={{background:'#f8fafc'}}>
            <th style={{textAlign:'left',padding:'8px 12px'}}>평가 ID</th>
            <th style={{textAlign:'left',padding:'8px 12px'}}>유형</th>
            <th style={{textAlign:'left',padding:'8px 12px'}}>상태</th>
            <th style={{textAlign:'left',padding:'8px 12px'}}>시작</th>
            <th style={{padding:'8px 12px'}}></th>
          </tr></thead>
          <tbody>
            {items.map((e:any,i:number)=>(
              <tr key={i} style={{borderTop:'1px solid #e1e6ef'}}>
                <td style={{padding:'8px 12px',fontFamily:'monospace',fontSize:12}}>{e.evaluation_id?.slice(0,8)}…</td>
                <td style={{padding:'8px 12px',fontSize:12,color:'#64748b'}}>{e.evaluation_type ?? '—'}</td>
                <td style={{padding:'8px 12px'}}>{badge(e.status ?? e.state)}</td>
                <td style={{padding:'8px 12px',color:'#64748b',fontSize:12}}>{e.started_at?.slice(0,19) ?? '—'}</td>
                <td style={{padding:'8px 12px',display:'flex',gap:8}}>
                  <Link to={`/evaluations/${e.evaluation_id}/matrix`}>혼동행렬</Link>
                  <Link to={`/evaluations/${e.evaluation_id}/bleed`}>Bleed</Link>
                </td>
              </tr>
            ))}
          </tbody>
        </table>
        {items.length === 0 && <p style={{color:'#64748b',padding:12}}>평가 결과가 없습니다.</p>}
        <Pagination page={page} total={total} pageSize={pageSize} onPage={setPage} onPageSize={setPageSize} />
      </Panel>
    </>
  );
}
