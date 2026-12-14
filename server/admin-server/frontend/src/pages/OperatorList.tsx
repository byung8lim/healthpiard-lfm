import { useEffect, useState } from 'react';
import { Link } from 'react-router-dom';
import Panel from '../components/common/Panel';
import LoadingSpinner from '../components/common/LoadingSpinner';
import ErrorMessage from '../components/common/ErrorMessage';
import Pagination from '../components/common/Pagination';
import { operatorsApi } from '../api/operators';

export default function OperatorList() {
  const [items, setItems] = useState<any[]>([]);
  const [total, setTotal] = useState(0);
  const [page, setPage] = useState(1);
  const [pageSize, setPageSize] = useState(20);
  const [role, setRole] = useState('');
  const [search, setSearch] = useState('');
  const [inputVal, setInputVal] = useState('');
  const [err, setErr] = useState('');
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    setLoading(true); setErr('');
    const p: Record<string,string> = { page: String(page), page_size: String(pageSize) };
    if (role) p.role = role;
    if (search) p.q = search;
    operatorsApi.list(p).then((d: any) => {
      setItems(d?.items ?? []); setTotal(d?.total ?? 0); setLoading(false);
    }).catch((e: Error) => { setErr(e.message); setLoading(false); });
  }, [page, pageSize, role, search]);

  function changeRole(v: string) { setRole(v); setPage(1); }
  function submitSearch(e: React.FormEvent) { e.preventDefault(); setSearch(inputVal); setPage(1); }

  if (loading) return <LoadingSpinner />;
  if (err) return <ErrorMessage message={err} />;
  return (
    <>
      <div style={{display:'flex',justifyContent:'space-between',alignItems:'center',marginBottom:16}}>
        <h1 style={{margin:0}}>운영자 목록</h1>
        <Link to="/operators/new"><button>+ 운영자 등록</button></Link>
      </div>
      <div style={{display:'flex',gap:12,marginBottom:12,flexWrap:'wrap',alignItems:'center'}}>
        <label style={{fontSize:13}}>역할:&nbsp;
          <select value={role} onChange={e=>changeRole(e.target.value)} style={{padding:'4px 8px',borderRadius:4,border:'1px solid #d1d5db'}}>
            <option value="">전체</option>
            <option value="admin">admin</option>
            <option value="operator">operator</option>
            <option value="viewer">viewer</option>
          </select>
        </label>
        <form onSubmit={submitSearch} style={{display:'flex',gap:4}}>
          <input value={inputVal} onChange={e=>setInputVal(e.target.value)} placeholder="이름/이메일 검색" style={{padding:'4px 8px',borderRadius:4,border:'1px solid #d1d5db',fontSize:13,width:160}} />
          <button type="submit" style={{padding:'4px 10px',fontSize:13}}>검색</button>
        </form>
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
                <td style={{padding:'8px 12px',fontSize:12,color:'#64748b'}}>{o.email ?? '—'}</td>
                <td style={{padding:'8px 12px'}}>{o.role ?? '—'}</td>
                <td style={{padding:'8px 12px'}}><Link to={`/operators/${o.operator_id}`}>상세</Link></td>
              </tr>
            ))}
          </tbody>
        </table>
        {items.length === 0 && <p style={{color:'#64748b',padding:12}}>운영자가 없습니다.</p>}
        <Pagination page={page} total={total} pageSize={pageSize} onPage={setPage} onPageSize={setPageSize} />
      </Panel>
    </>
  );
}
