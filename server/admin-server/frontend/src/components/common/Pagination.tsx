interface Props { page: number; total: number; limit: number; onChange: (p: number) => void; }
export default function Pagination({ page, total, limit, onChange }: Props) {
  const pages = Math.ceil(total / limit);
  if (pages <= 1) return null;
  return (
    <div style={{display:'flex',gap:6,margin:'16px 0'}}>
      <button disabled={page<=1} onClick={()=>onChange(page-1)} style={{background:'#e2e8f0',color:'#172033'}}>이전</button>
      <span style={{lineHeight:'36px',fontSize:14}}>{page} / {pages}</span>
      <button disabled={page>=pages} onClick={()=>onChange(page+1)} style={{background:'#e2e8f0',color:'#172033'}}>다음</button>
    </div>
  );
}
