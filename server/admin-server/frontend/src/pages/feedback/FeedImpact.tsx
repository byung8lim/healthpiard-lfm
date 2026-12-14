import { useState } from 'react';
import { useApi } from '../../components/common/hooks';

interface ImpactRow { class_name: string; feedback_count: number; impact_score: number; affected_accuracy_delta: number; recommended_action: string; }
interface ImpactData { rows: ImpactRow[]; generated_at: string; }

export default function FeedImpact() {
  const { data, error, reload } = useApi<ImpactData>('/api/v1/field-feedback/impact-report');

  const ACTION_LABEL: Record<string, string> = { retrain: '재학습 권장', isolate: '격리 권장', monitor: '모니터링', none: '조치 불필요' };

  return (
    <>
      <div className="page-header">
        <h1>피드백 영향 분석 보고서</h1>
        <button className="btn-secondary" onClick={reload}>새로고침</button>
      </div>
      {error && <div className="error-toast">{error}<button onClick={reload}>재시도</button></div>}
      {data?.generated_at && (
        <p style={{ fontSize: 12, color: '#64748b', marginBottom: 16 }}>생성일: {new Date(data.generated_at).toLocaleString('ko-KR')}</p>
      )}
      <div className="card">
        <div className="tbl-wrap">
          <table>
            <thead><tr><th>클래스명</th><th>피드백 수</th><th>영향 점수</th><th>정확도 변화</th><th>권장 조치</th></tr></thead>
            <tbody>
              {data?.rows.map(r => (
                <tr key={r.class_name}>
                  <td>{r.class_name}</td>
                  <td>{r.feedback_count}</td>
                  <td>{r.impact_score.toFixed(3)}</td>
                  <td style={{ color: r.affected_accuracy_delta < 0 ? '#e53e3e' : '#2d7a4f' }}>
                    {r.affected_accuracy_delta > 0 ? '+' : ''}{(r.affected_accuracy_delta*100).toFixed(2)}%
                  </td>
                  <td><span className={`badge ${r.recommended_action === 'retrain' ? 'badge-warn' : r.recommended_action === 'isolate' ? 'badge-err' : 'badge-gray'}`}>{ACTION_LABEL[r.recommended_action] ?? r.recommended_action}</span></td>
                </tr>
              ))}
              {!data?.rows.length && <tr><td colSpan={5} className="empty-state">데이터가 없습니다.</td></tr>}
            </tbody>
          </table>
        </div>
      </div>
    </>
  );
}
