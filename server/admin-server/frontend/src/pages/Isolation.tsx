import { useEffect, useState } from 'react';
import { Link } from 'react-router-dom';
import Panel from '../components/common/Panel';
import LoadingSpinner from '../components/common/LoadingSpinner';
import ErrorMessage from '../components/common/ErrorMessage';
import Pagination from '../components/common/Pagination';
import { isolationApi } from '../api/isolation';

const REASONS = ['', 'noise', 'bleed', 'mislabel', 'duplicate', 'other'];

function badge(val: string) {
  const v = val?.toLowerCase();
  const bg = v==='accepted'||v==='restored'?'#dcfce7': v==='rejected'?'#fee2e2': v==='pending'||v==='review'?'#fef9c3':'#f1f5f9';
  const c = v==='accepted'||v==='restored'?'#166534': v==='rejected'?'#991b1b': v==='pending'||v==='review'?'#854d0e':'#64748b';
  return <span style={{padding:'2px 8px',borderRadius:12,fontSize:12,background:bg,color:c}}>{val||'—'}</span>;
}

export default function IsolationList() {
  const [items, setItems] = useState<any[]>([]);
  const [total, setTotal] = useState(0);
  const [page, setPage] = useState(1);
  const [pageSize, setPageSize] = useState(20);
  const [reason, setReason] = useState('');
  const [err, setErr] = useState('');
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    setLoading(true); setErr('');
    const p: Record<string,string> = { page: String(page), page_size: String(pageSize) };
    if (reason) p.reason = reason;
    isolationApi.list(p).then((d: any) => {
      setItems(d?.items ?? []); setTotal(d?.total ?? 0); setLoading(false);
    }).catch((e: Error) => { setErr(e.message); setLoading(false); });
  }, [page, pageSize, reason]);

  function changeReason(v: string) { setReason(v); setPage(1); }

  if (loading) return <LoadingSpinner />;
  if (err) return <ErrorMessage message={err} />;
  return (
    <>
      <div style={{display:'flex',justifyContent:'space-between',alignItems:'center',marginBottom:16}}>
        <h1 style={{margin:0}}>격리 이미지 목록</h1>
        <Link to="/isolation/bulk"><button>일괄 격리 검토</button></Link>
      </div>
      <div style={{display:'flex',gap:12,marginBottom:12,flexWrap:'wrap'}}>
        <label style={{fontSize:13}}>격리 사유:&nbsp;
          <select value={reason} onChange={e=>changeReason(e.target.value)} style={{padding:'4px 8px',borderRadius:4,border:'1px solid #d1d5db'}}>
            {REASONS.map(r=><option key={r} value={r}>{r||'전체'}</option>)}
          </select>
        </label>
      </div>
      <Panel title="">
        <table style={{width:'100%',borderCollapse:'collapse',fontSize:14}}>
          <thead><tr style={{background:'#f8fafc'}}>
            <th style={{textAlign:'left',padding:'8px 12px'}}>ID</th>
            <th style={{textAlign:'left',padding:'8px 12px'}}>클래스</th>
            <th style={{textAlign:'left',padding:'8px 12px'}}>격리 사유</th>
            <th style={{textAlign:'left',padding:'8px 12px'}}>상태</th>
            <th style={{textAlign:'left',padding:'8px 12px'}}>격리일</th>
            <th style={{padding:'8px 12px'}}></th>
          </tr></thead>
          <tbody>
            {items.map((r:any,i:number)=>(
              <tr key={i} style={{borderTop:'1px solid #e1e6ef'}}>
                <td style={{padding:'8px 12px',fontFamily:'monospace',fontSize:12}}>{(r.isolation_id ?? r.image_id)?.slice(0,8)}…</td>
                <td style={{padding:'8px 12px'}}>{r.label ?? '—'}</td>
                <td style={{padding:'8px 12px',fontSize:12,color:'#64748b'}}>{r.reason ?? '—'}</td>
                <td style={{padding:'8px 12px'}}>{badge(r.state)}</td>
                <td style={{padding:'8px 12px',color:'#64748b',fontSize:12}}>{r.created_at?.slice(0,10) ?? '—'}</td>
                <td style={{padding:'8px 12px'}}><Link to={`/isolation/${r.isolation_id ?? r.image_id}`}>상세</Link></td>
              </tr>
            ))}
          </tbody>
        </table>
        {items.length === 0 && <p style={{color:'#64748b',padding:12}}>격리 이미지가 없습니다.</p>}
        <Pagination page={page} total={total} pageSize={pageSize} onPage={setPage} onPageSize={setPageSize} />
      </Panel>
    </>
  );
}
