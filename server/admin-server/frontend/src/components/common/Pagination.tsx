interface Props {
  page: number;
  pageSize: number;
  total: number;
  onPage: (p: number) => void;
  onPageSize: (s: number) => void;
}

const sizes = [10, 20, 30, 50, 100];

export default function Pagination({ page, pageSize, total, onPage, onPageSize }: Props) {
  const pages = Math.max(1, Math.ceil(total / pageSize));
  const end = Math.min(page * pageSize, total);
  const start = end > (page - 1) * pageSize ? (page - 1) * pageSize + 1 : 0;
  const first = Math.max(1, Math.min(page - 1, pages - 2));
  const displayed = Array.from({ length: Math.min(3, pages) }, (_, index) => first + index);

  return <nav className="pagination" aria-label="페이지 이동">
    <label>페이지당 건수 <select value={pageSize} onChange={event => {
      onPageSize(Number(event.target.value));
      onPage(1);
    }}>
      {sizes.map(size => <option key={size} value={size}>{size}</option>)}
    </select></label>
    <span>총 {total.toLocaleString('ko-KR')}건 중 {start}–{start === 0 ? 0 : end}</span>
    <div className="pagination-buttons">
      <button onClick={() => onPage(page - 1)} disabled={page <= 1}>이전</button>
      {displayed.map(number => <button key={number} onClick={() => onPage(number)}
        aria-current={number === page ? 'page' : undefined}>{number}</button>)}
      <button onClick={() => onPage(page + 1)} disabled={page >= pages}>다음</button>
    </div>
  </nav>;
}
