import { useEffect, useState } from 'react';
import { Link } from 'react-router-dom';
import Panel from '../components/common/Panel';
import LoadingSpinner from '../components/common/LoadingSpinner';
import ErrorMessage from '../components/common/ErrorMessage';
import Pagination from '../components/common/Pagination';
import { cycleApi } from '../api/cycle';

function badge(val: string) {
  const v = val?.toLowerCase();
  const bg = v==='running'||v==='active'||v==='done'||v==='completed'?'#dcfce7': v==='failed'||v==='error'?'#fee2e2': v==='pending'||v==='queued'||v==='draft'?'#fef9c3':'#f1f5f9';
  const c = v==='running'||v==='active'||v==='done'||v==='completed'?'#166534': v==='failed'||v==='error'?'#991b1b': v==='pending'||v==='queued'||v==='draft'?'#854d0e':'#64748b';
  return <span style={{padding:'2px 8px',borderRadius:12,fontSize:12,background:bg,color:c}}>{val||'—'}</span>;
}

export default function CycleList() {
  const [items, setItems] = useState<any[]>([]);
  const [total, setTotal] = useState(0);
  const [page, setPage] = useState(1);
  const [pageSize, setPageSize] = useState(20);
  const [state, setState] = useState('');
  const [err, setErr] = useState('');
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    setLoading(true); setErr('');
    const p: Record<string,string> = { page: String(page), page_size: String(pageSize) };
    if (state) p.state = state;
    cycleApi.list(p).then((d: any) => {
      setItems(d?.items ?? []); setTotal(d?.total ?? 0); setLoading(false);
    }).catch((e: Error) => { setErr(e.message); setLoading(false); });
  }, [page, pageSize, state]);

  function changeState(v: string) { setState(v); setPage(1); }

  if (loading) return <LoadingSpinner />;
  if (err) return <ErrorMessage message={err} />;
  return (
    <>
      <div style={{display:'flex',justifyContent:'space-between',alignItems:'center',marginBottom:16}}>
        <h1 style={{margin:0}}>자동 반복 학습 목록</h1>
      </div>
      <div style={{display:'flex',gap:12,marginBottom:12,flexWrap:'wrap'}}>
        <label style={{fontSize:13}}>상태:&nbsp;
          <select value={state} onChange={e=>changeState(e.target.value)} style={{padding:'4px 8px',borderRadius:4,border:'1px solid #d1d5db'}}>
            <option value="">전체</option>
            <option value="pending">pending</option>
            <option value="running">running</option>
            <option value="done">done</option>
            <option value="failed">failed</option>
          </select>
        </label>
      </div>
      <Panel title="">
        <table style={{width:'100%',borderCollapse:'collapse',fontSize:14}}>
          <thead><tr style={{background:'#f8fafc'}}>
            <th style={{textAlign:'left',padding:'8px 12px'}}>Cycle ID</th>
            <th style={{textAlign:'left',padding:'8px 12px'}}>상태</th>
            <th style={{textAlign:'left',padding:'8px 12px'}}>반복</th>
            <th style={{textAlign:'left',padding:'8px 12px'}}>시작</th>
            <th style={{padding:'8px 12px'}}></th>
          </tr></thead>
          <tbody>
            {items.map((c:any,i:number)=>(
              <tr key={i} style={{borderTop:'1px solid #e1e6ef'}}>
                <td style={{padding:'8px 12px',fontFamily:'monospace',fontSize:12}}>{c.cycle_id?.slice(0,8)}…</td>
                <td style={{padding:'8px 12px'}}>{badge(c.state)}</td>
                <td style={{padding:'8px 12px'}}>{c.iteration_count ?? '—'}</td>
                <td style={{padding:'8px 12px',color:'#64748b'}}>{c.created_at?.slice(0,19) ?? '—'}</td>
                <td style={{padding:'8px 12px'}}><Link to={`/cycles/${c.cycle_id}`}>상세</Link></td>
              </tr>
            ))}
          </tbody>
        </table>
        {items.length === 0 && <p style={{color:'#64748b',padding:12}}>자동 학습 사이클이 없습니다.</p>}
        <Pagination page={page} total={total} pageSize={pageSize} onPage={setPage} onPageSize={setPageSize} />
      </Panel>
    </>
  );
}
