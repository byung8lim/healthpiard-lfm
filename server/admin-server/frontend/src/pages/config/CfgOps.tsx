import { useState } from 'react';
import { useApi } from '../../components/common/hooks';
import { api } from '../../api/client';

interface ConfigEntry { key: string; namespace: string; value: string; value_type: string; description: string; updated_at: string; }
interface ConfigData { entries: ConfigEntry[]; }

const KEY_LABEL: Record<string, string> = {
  'train.min_class_accuracy': '클래스별 최소 정확도', 'train.min_release_class_count': '최소 릴리스 클래스 수',
  'train.min_images_per_class': '클래스별 최소 이미지 수', 'train.max_quantization_drop': '최대 양자화 정밀도 하락',
  'train.epochs': '학습 에폭 수', 'train.learning_rate': '학습률',
};

export default function CfgOps() {
  const { data, error, reload } = useApi<ConfigData>('/api/v1/config');
  const [editing, setEditing] = useState<Record<string, string>>({});
  const [saving, setSaving] = useState<string | null>(null);

  async function handleSave(key: string, namespace: string) {
    const val = editing[key];
    if (val === undefined) return;
    setSaving(key);
    try {
      await api('/api/v1/config', { method: 'PUT', body: JSON.stringify({ namespace, key, value: val }) });
      reload(); setEditing(e => { const c = {...e}; delete c[key]; return c; });
    } catch (e) { alert((e as Error).message); }
    finally { setSaving(null); }
  }

  return (
    <>
      <div className="page-header">
        <h1>품질 기준 설정</h1>
        <button className="btn-secondary" onClick={() => window.location.href = '/config/history'}>변경 이력 →</button>
      </div>
      {error && <div className="error-toast">{error}<button onClick={reload}>재시도</button></div>}
      <div className="card">
        <p style={{ fontSize: 13, color: '#64748b', marginBottom: 16 }}>어드민 서버 재배포 없이 런타임 설정을 변경합니다. 변경 즉시 차기 파이프라인 실행에 반영됩니다.</p>
        <div className="tbl-wrap">
          <table>
            <thead><tr><th>설정 항목</th><th>현재값</th><th>유형</th><th>수정</th><th>액션</th></tr></thead>
            <tbody>
              {data?.entries.map(e => {
                const isEditing = editing[e.key] !== undefined;
                return (
                  <tr key={e.key}>
                    <td>
                      <div>{KEY_LABEL[`${e.namespace}.${e.key}`] ?? e.key}</div>
                      <div style={{ fontSize: 11, color: '#64748b' }}>{e.description}</div>
                    </td>
                    <td><code style={{ fontSize: 13 }}>{e.value}</code></td>
                    <td><span className="badge badge-gray">{e.value_type}</span></td>
                    <td>
                      {isEditing ? (
                        <input value={editing[e.key]} onChange={ev => setEditing(ed => ({ ...ed, [e.key]: ev.target.value }))} style={{ width: 120, padding: '4px 8px' }} />
                      ) : (
                        <span style={{ color: '#64748b', fontSize: 12 }}>{new Date(e.updated_at).toLocaleDateString('ko-KR')}</span>
                      )}
                    </td>
                    <td>
                      {isEditing ? (
                        <div style={{ display: 'flex', gap: 6 }}>
                          <button className="btn-primary" style={{ fontSize: 12, padding: '4px 8px' }} disabled={saving === e.key} onClick={() => handleSave(e.key, e.namespace)}>저장</button>
                          <button className="btn-secondary" style={{ fontSize: 12, padding: '4px 8px' }} onClick={() => setEditing(ed => { const c = {...ed}; delete c[e.key]; return c; })}>취소</button>
                        </div>
                      ) : (
                        <button className="btn-secondary" style={{ fontSize: 12, padding: '4px 8px' }} onClick={() => setEditing(ed => ({ ...ed, [e.key]: e.value }))}>수정</button>
                      )}
                    </td>
                  </tr>
                );
              })}
              {!data?.entries.length && <tr><td colSpan={5} className="empty-state">데이터가 없습니다.</td></tr>}
            </tbody>
          </table>
        </div>
      </div>
    </>
  );
}
