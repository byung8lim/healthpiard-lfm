const MAP: Record<string, [string, string]> = {
  active: ['badge-ok', '활성'], succeeded: ['badge-ok', '완료'], done: ['badge-ok', '완료'],
  approved: ['badge-ok', '승인'], released: ['badge-ok', '릴리스됨'], healthy: ['badge-ok', '정상'],
  failed: ['badge-err', '실패'], bleed: ['badge-err', '블리클래스'], rejected: ['badge-err', '거부'],
  pending: ['badge-warn', '대기중'], draft: ['badge-warn', '임시'], warning: ['badge-warn', '경고'],
  retired: ['badge-gray', '비활성'], inactive: ['badge-gray', '비활성'],
  running: ['badge-info', '실행중'], evaluating: ['badge-info', '평가중'],
};
export default function StatusBadge({ status }: { status: string }) {
  const [cls, label] = MAP[status] ?? ['badge-gray', status];
  return <span className={`badge ${cls}`}>{label}</span>;
}
