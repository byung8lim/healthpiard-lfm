import { useParams, useNavigate } from 'react-router-dom';
import { useApi } from '../../components/common/hooks';

interface MatrixData { class_names: string[]; matrix: number[][]; }

function cellColor(val: number, max: number): string {
  if (max === 0) return '#fff';
  const intensity = val / max;
  const r = Math.round(255 - intensity * (255 - 45));
  const g = Math.round(255 - intensity * (255 - 122));
  const b = Math.round(255 - intensity * (255 - 79));
  return `rgb(${r},${g},${b})`;
}

export default function EvalMatrix() {
  const { id } = useParams<{ id: string }>();
  const nav = useNavigate();
  const { data, error, reload } = useApi<MatrixData>(`/api/v1/evaluations/${id}/confusion-matrix`);

  if (!data && !error) return <p style={{ padding: 24, color: '#64748b' }}>불러오는 중...</p>;
  if (error) return <div className="error-toast">{error}<button onClick={reload}>재시도</button></div>;

  const maxVal = Math.max(...(data?.matrix.flat() ?? [1]));

  return (
    <>
      <div className="page-header">
        <h1>혼동 행렬</h1>
        <div style={{ display: 'flex', gap: 10 }}>
          <button className="btn-secondary" onClick={() => nav('/evaluations')}>← 목록</button>
          <button className="btn-secondary" onClick={() => nav(`/evaluations/${id}/bleed`)}>블리클래스 →</button>
        </div>
      </div>
      <div className="card">
        <p style={{ fontSize: 13, color: '#64748b', marginBottom: 16 }}>행: 실제 클래스 / 열: 예측 클래스. 대각선이 정답, 대각선 외가 오분류.</p>
        <div className="heatmap-wrap">
          <table className="heatmap-table">
            <thead>
              <tr>
                <th style={{ background: '#1a2332', color: '#fff', padding: 6, fontSize: 11 }}>실제\예측</th>
                {data!.class_names.map(c => <th key={c} style={{ background: '#1a2332', color: '#fff', padding: 6, fontSize: 11, maxWidth: 60, overflow: 'hidden', textOverflow: 'ellipsis', whiteSpace: 'nowrap' }}>{c}</th>)}
              </tr>
            </thead>
            <tbody>
              {data!.matrix.map((row, ri) => (
                <tr key={ri}>
                  <th style={{ background: '#1a2332', color: '#fff', padding: 6, fontSize: 11, textAlign: 'left', maxWidth: 80, overflow: 'hidden', textOverflow: 'ellipsis', whiteSpace: 'nowrap' }}>{data!.class_names[ri]}</th>
                  {row.map((val, ci) => (
                    <td key={ci} style={{ background: cellColor(val, maxVal), color: val/maxVal > 0.5 ? '#fff' : '#172033', fontWeight: ri === ci ? 700 : 400 }}>
                      {val}
                    </td>
                  ))}
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </div>
    </>
  );
}
