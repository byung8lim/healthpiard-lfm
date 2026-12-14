const green = '#2d7a4f';
const amber = '#d69e2e';
const red = '#e53e3e';
const blue = '#3182ce';
const gray = '#718096';

const STATUS_MAP: Record<string, [string, string]> = {
  draft: ['임시', amber], active: ['활성', green], retired: ['비활성', gray],
  pending: ['대기중', amber], queued: ['대기중', amber], running: ['실행중', blue],
  done: ['완료', green], complete: ['완료', green], completed: ['완료', green],
  failed: ['실패', red], error: ['오류', red], pass: ['통과', green], fail: ['미달', red],
  bleed: ['블리클래스', red], isolated: ['격리됨', red], approved: ['승인대기', amber],
  released: ['배포중', blue], restored: ['복원됨', green], ready: ['준비', green],
  succeeded: ['??', green], evaluated: ['?? ??', green], accepted: ['??', green],
  review: ['?? ??', amber], isolate: ['???', red], rejected: ['??', red],
  held: ['???', red], reviewed: ['?? ??', green], candidate: ['????', amber],
  blocked: ['??', red], deprecated: ['?? ??', gray], revoked: ['??', gray],
  cancelled: ['취소', gray], paused: ['일시정지', gray], hold: ['보류', amber],
};

export function statusLabel(status?: string | null) {
  return STATUS_MAP[status?.toLowerCase() ?? '']?.[0] ?? '—';
}

export default function StatusBadge({ status }: { status?: string | null }) {
  const color = STATUS_MAP[status?.toLowerCase() ?? '']?.[1] ?? gray;
  return <span className="status-badge" style={{ color, backgroundColor: color + '26' }}>
    {statusLabel(status)}
  </span>;
}
