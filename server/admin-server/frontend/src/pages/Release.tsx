import { useEffect, useState } from 'react';
import { Link } from 'react-router-dom';
import Panel from '../components/common/Panel';
import LoadingSpinner from '../components/common/LoadingSpinner';
import ErrorMessage from '../components/common/ErrorMessage';
import Pagination from '../components/common/Pagination';
import { releaseApi } from '../api/release';

function badge(val: string) {
  const v = val?.toLowerCase();
  const bg = v==='approved'||v==='active'||v==='released'?'#dcfce7': v==='rejected'||v==='failed'?'#fee2e2': v==='pending'||v==='draft'?'#fef9c3':'#f1f5f9';
  const c = v==='approved'||v==='active'||v==='released'?'#166534': v==='rejected'||v==='failed'?'#991b1b': v==='pending'||v==='draft'?'#854d0e':'#64748b';
  return <span style={{padding:'2px 8px',borderRadius:12,fontSize:12,background:bg,color:c}}>{val||'—'}</span>;
}

export default function ReleaseList() {
  const [items, setItems] = useState<any[]>([]);
  const [total, setTotal] = useState(0);
  const [page, setPage] = useState(1);
  const [pageSize, setPageSize] = useState(20);
  const [status, setStatus] = useState('');
  const [err, setErr] = useState('');
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    setLoading(true); setErr('');
    const p: Record<string,string> = { page: String(page), page_size: String(pageSize) };
    if (status) p.status = status;
    releaseApi.list(p).then((d: any) => {
      setItems(d?.items ?? []); setTotal(d?.total ?? 0); setLoading(false);
    }).catch((e: Error) => { setErr(e.message); setLoading(false); });
  }, [page, pageSize, status]);

  function changeStatus(v: string) { setStatus(v); setPage(1); }

  if (loading) return <LoadingSpinner />;
  if (err) return <ErrorMessage message={err} />;
  return (
    <>
      <div style={{display:'flex',justifyContent:'space-between',alignItems:'center',marginBottom:16}}>
        <h1 style={{margin:0}}>릴리스 목록</h1>
        <Link to="/releases/build"><button>+ 릴리스 빌드</button></Link>
      </div>
      <div style={{display:'flex',gap:12,marginBottom:12,flexWrap:'wrap'}}>
        <label style={{fontSize:13}}>상태:&nbsp;
          <select value={status} onChange={e=>changeStatus(e.target.value)} style={{padding:'4px 8px',borderRadius:4,border:'1px solid #d1d5db'}}>
            <option value="">전체</option>
            <option value="pending">pending</option>
            <option value="approved">approved</option>
            <option value="rejected">rejected</option>
            <option value="released">released</option>
          </select>
        </label>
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
                <td style={{padding:'8px 12px'}}>{badge(r.state ?? r.status)}</td>
                <td style={{padding:'8px 12px'}}>{r.class_count ?? '—'}</td>
                <td style={{padding:'8px 12px',color:'#64748b',fontSize:12}}>{r.created_at?.slice(0,19) ?? '—'}</td>
                <td style={{padding:'8px 12px'}}><Link to={`/releases/${r.release_id}`}>상세</Link></td>
              </tr>
            ))}
          </tbody>
        </table>
        {items.length === 0 && <p style={{color:'#64748b',padding:12}}>릴리스가 없습니다.</p>}
        <Pagination page={page} total={total} pageSize={pageSize} onPage={setPage} onPageSize={setPageSize} />
      </Panel>
    </>
  );
}
