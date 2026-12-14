import { useParams, useNavigate } from 'react-router-dom';
import { useApi } from '../../components/common/hooks';
import { api } from '../../api/client';

interface BleedClass { class_id: string; class_name: string; bleed_score: number; affected_classes: string[]; false_positive_rate: number; }
interface BleedData { bleed_classes: BleedClass[]; }

export default function EvalBleed() {
  const { id } = useParams<{ id: string }>();
  const nav = useNavigate();
  const { data, error, reload } = useApi<BleedData>(`/api/v1/evaluations/${id}/bleed-classes`);

  async function handleExclude(classId: string) {
    if (!confirm('이 클래스를 릴리스에서 제외하시겠습니까?')) return;
    try {
      await api(`/api/v1/evaluations/${id}/bleed-classes/${classId}/exclude`, { method: 'POST' });
      reload();
    } catch (e) { alert((e as Error).message); }
  }

  if (!data && !error) return <p style={{ padding: 24, color: '#64748b' }}>불러오는 중...</p>;
  if (error) return <div className="error-toast">{error}<button onClick={reload}>재시도</button></div>;

  return (
    <>
      <div className="page-header">
        <h1>블리클래스 분석</h1>
        <div style={{ display: 'flex', gap: 10 }}>
          <button className="btn-secondary" onClick={() => nav('/evaluations')}>← 목록</button>
          <button className="btn-secondary" onClick={() => nav(`/evaluations/${id}/matrix`)}>← 혼동행렬</button>
        </div>
      </div>

      {data!.bleed_classes.length === 0 ? (
        <div className="card"><p className="empty-state">블리클래스가 탐지되지 않았습니다.</p></div>
      ) : (
        <div className="card">
          <p style={{ fontSize: 13, color: '#64748b', marginBottom: 16 }}>
            타 클래스 2개 이상의 정확도를 하락시키는 클래스. 릴리스 제외 처리가 가능합니다.
          </p>
          <div className="tbl-wrap">
            <table>
              <thead><tr><th>클래스명</th><th>블리 점수</th><th>오분류율</th><th>영향 클래스</th><th>액션</th></tr></thead>
              <tbody>
                {data!.bleed_classes.map(c => (
                  <tr key={c.class_id}>
                    <td><span style={{ color: '#e53e3e', fontWeight: 600 }}>⚠ {c.class_name}</span></td>
                    <td>{c.bleed_score.toFixed(3)}</td>
                    <td>{(c.false_positive_rate*100).toFixed(1)}%</td>
                    <td>{c.affected_classes.join(', ')}</td>
                    <td>
                      <button className="btn-danger" style={{ fontSize: 12, padding: '4px 10px' }} onClick={() => handleExclude(c.class_id)}>
                        릴리스 제외
                      </button>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </div>
      )}
    </>
  );
}
