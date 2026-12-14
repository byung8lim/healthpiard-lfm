interface Props {
  total: number; page: number; perPage: number;
  onPage: (p: number) => void; onPerPage: (n: number) => void;
}
export default function Pagination({ total, page, perPage, onPage, onPerPage }: Props) {
  const totalPages = Math.max(1, Math.ceil(total / perPage));
  const start = (page - 1) * perPage + 1;
  const end = Math.min(page * perPage, total);
  return (
    <div className="pagination">
      <span className="info">총 {total}건 중 {start}–{end}</span>
      <select value={perPage} onChange={e => onPerPage(Number(e.target.value))}>
        {[10,20,30,50,100].map(n => <option key={n} value={n}>{n}건</option>)}
      </select>
      <button onClick={() => onPage(page-1)} disabled={page <= 1}>이전</button>
      {Array.from({ length: Math.min(5, totalPages) }, (_, i) => {
        const p = Math.max(1, Math.min(page - 2, totalPages - 4)) + i;
        if (p < 1 || p > totalPages) return null;
        return <button key={p} className={p === page ? 'active' : ''} onClick={() => onPage(p)}>{p}</button>;
      })}
      <button onClick={() => onPage(page+1)} disabled={page >= totalPages}>다음</button>
    </div>
  );
}
