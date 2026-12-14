import { useState } from 'react';
import { useParams, useNavigate } from 'react-router-dom';
import { useApi } from '../../components/common/hooks';
import StatusBadge from '../../components/common/StatusBadge';
import { api } from '../../api/client';

interface ClassDetail {
  class_id: string; display_name: string; code: string; description: string;
  status: string; image_count: number; accuracy: number | null;
  created_at: string; updated_at: string;
}

export default function ClassDetail() {
  const { id } = useParams<{ id: string }>();
  const nav = useNavigate();
  const { data, error, reload } = useApi<ClassDetail>(`/api/v1/classes/${id}`);
  const [saving, setSaving] = useState(false);
  const [name, setName] = useState('');
  const [desc, setDesc] = useState('');

  function fmt(dt: string) {
    const d = new Date(dt);
    return `${d.getFullYear()}-${String(d.getMonth()+1).padStart(2,'0')}-${String(d.getDate()).padStart(2,'0')} ${String(d.getHours()).padStart(2,'0')}:${String(d.getMinutes()).padStart(2,'0')}`;
  }

  async function handleSave() {
    setSaving(true);
    try {
      await api(`/api/v1/classes/${id}`, { method: 'PATCH', body: JSON.stringify({ display_name: name || data?.display_name, description: desc || data?.description }) });
      reload();
    } catch (e) { alert((e as Error).message); }
    finally { setSaving(false); }
  }

  if (!data && !error) return <p style={{ padding: 24, color: '#64748b' }}>불러오는 중...</p>;
  if (error) return <div className="error-toast">{error}<button onClick={reload}>재시도</button></div>;

  return (
    <>
      <div className="page-header">
        <h1>{data!.display_name}</h1>
        <div style={{ display: 'flex', gap: 10 }}>
          <button className="btn-secondary" onClick={() => nav('/classes')}>← 목록</button>
          <button className="btn-primary" onClick={handleSave} disabled={saving}>저장</button>
        </div>
      </div>

      <div className="detail-grid" style={{ marginBottom: 20 }}>
        {[
          ['코드', data!.code],
          ['상태', null],
          ['이미지 수', String(data!.image_count)],
          ['정확도', data!.accuracy != null ? `${(data!.accuracy*100).toFixed(1)}%` : '—'],
          ['등록일', fmt(data!.created_at)],
          ['수정일', fmt(data!.updated_at)],
        ].map(([label, val]) => (
          <div key={label as string} className="detail-item">
            <div className="di-label">{label}</div>
            <div className="di-value">
              {label === '상태' ? <StatusBadge status={data!.status} /> : val}
            </div>
          </div>
        ))}
      </div>

      <div className="card">
        <h2>정보 수정</h2>
        <div className="form-grid">
          <div className="form-field">
            <label>클래스명</label>
            <input value={name || data!.display_name} onChange={e => setName(e.target.value)} />
          </div>
          <div className="form-field">
            <label>설명</label>
            <input value={desc || data!.description} onChange={e => setDesc(e.target.value)} />
          </div>
        </div>
      </div>
    </>
  );
}
