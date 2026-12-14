import { useParams, useNavigate } from 'react-router-dom';
import { useApi } from '../../components/common/hooks';
import { api } from '../../api/client';

interface FeedDetail { event_id: string; class_name: string; feedback_type: string; status: string; image_id: string; operator_note: string | null; }

export default function FeedVerify() {
  const { id } = useParams<{ id: string }>();
  const nav = useNavigate();
  const { data, error, reload } = useApi<FeedDetail>(`/api/v1/field-feedback/${id}`);

  async function verify(verdict: 'accept' | 'reject') {
    const note = prompt('검증 메모 (선택):') ?? '';
    try {
      await api(`/admin-api/field-feedback/${id}/blind-verifications`, {
        method: 'POST', body: JSON.stringify({ verdict, note }),
      });
      nav('/feedback');
    } catch (e) { alert((e as Error).message); }
  }

  if (!data && !error) return <p style={{ padding: 24, color: '#64748b' }}>불러오는 중...</p>;
  if (error) return <div className="error-toast">{error}<button onClick={reload}>재시도</button></div>;

  const TYPE_LABEL: Record<string, string> = { misclassified: '오분류', noisy: '노이즈', low_quality: '저품질', correct: '정상' };

  return (
    <>
      <div className="page-header">
        <h1>맹검 검증</h1>
        <button className="btn-secondary" onClick={() => nav('/feedback')}>← 목록</button>
      </div>
      <div style={{ display: 'grid', gridTemplateColumns: '300px 1fr', gap: 20 }}>
        <div className="card" style={{ display: 'flex', flexDirection: 'column', alignItems: 'center', justifyContent: 'center', minHeight: 280 }}>
          <div style={{ width: '100%', aspectRatio: '1', background: '#e8ecf4', borderRadius: 8, display: 'flex', alignItems: 'center', justifyContent: 'center', color: '#64748b', fontSize: 13 }}>이미지 미리보기</div>
        </div>
        <div>
          <div className="detail-grid" style={{ marginBottom: 20 }}>
            {[['클래스', data!.class_name], ['피드백 유형', TYPE_LABEL[data!.feedback_type] ?? data!.feedback_type]].map(([label, val]) => (
              <div key={label as string} className="detail-item">
                <div className="di-label">{label}</div>
                <div className="di-value">{val}</div>
              </div>
            ))}
          </div>
          {data!.operator_note && (
            <div className="card">
              <h2>운영자 메모</h2>
              <p style={{ fontSize: 13, color: '#64748b' }}>{data!.operator_note}</p>
            </div>
          )}
          <div className="form-actions" style={{ marginTop: 20 }}>
            <button className="btn-success" onClick={() => verify('accept')}>✓ 피드백 수용</button>
            <button className="btn-danger" onClick={() => verify('reject')}>✗ 피드백 거부</button>
          </div>
        </div>
      </div>
    </>
  );
}
