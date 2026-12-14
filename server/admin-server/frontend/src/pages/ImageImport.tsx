import { useState, useEffect } from 'react';
import Panel from '../components/common/Panel';
import ErrorMessage from '../components/common/ErrorMessage';
import { imagesApi } from '../api/images';
import { classesApi } from '../api/classes';

export default function ImageImport() {
  const [classes, setClasses] = useState<any[]>([]);
  const [classesLoading, setClassesLoading] = useState(true);
  const [classesErr, setClassesErr] = useState('');
  const [classVersionId, setClassVersionId] = useState('');
  const [files, setFiles] = useState<FileList | null>(null);
  const [result, setResult] = useState<any>(null);
  const [err, setErr] = useState('');
  const [loading, setLoading] = useState(false);

  useEffect(() => {
    classesApi.list()
      .then((d: any) => setClasses(d.items ?? []))
      .catch((e: Error) => setClassesErr(e.message))
      .finally(() => setClassesLoading(false));
  }, []);

  async function submit() {
    if (!classVersionId) { setErr('클래스를 선택하세요.'); return; }
    if (!files || files.length === 0) { setErr('파일을 선택하세요.'); return; }
    setLoading(true); setErr(''); setResult(null);
    try {
      const r = await imagesApi.import(classVersionId, Array.from(files));
      setResult(r);
    } catch(e:any) { setErr(e.message); }
    finally { setLoading(false); }
  }

  return (
    <>
      <h1 style={{marginTop:0}}>이미지 Import</h1>
      <Panel title="">
        {err && <ErrorMessage message={err} />}
        <div style={{display:'grid',gap:12,maxWidth:480}}>
          <label>클래스 선택 *<br/>
            <select
              style={{width:'100%',padding:'6px 8px',borderRadius:4,border:'1px solid #d1d5db'}}
              value={classVersionId}
              onChange={e => setClassVersionId(e.target.value)}
            >
              <option value="">-- 클래스를 선택하세요 --</option>
              {classes.map((c: any) => (
                <option key={c.version_id} value={c.version_id}>
                  {c.display_name || c.class_id} ({c.lifecycle_state})
                </option>
              ))}
            </select>
          </label>
          <label>이미지 파일 선택 * (JPG/PNG/WEBP, 복수 선택 가능)<br/>
            <input type="file" multiple accept=".jpg,.jpeg,.png,.webp,image/*" onChange={e=>setFiles(e.target.files)} />
          </label>
          <button onClick={submit} disabled={loading} style={{padding:'8px 16px'}}>
            {loading ? '업로드 중…' : 'Import 실행'}
          </button>
        </div>
        {result && (
          <div style={{marginTop:16,padding:12,background:'#f0fdf4',borderRadius:6,fontSize:14}}>
            <strong>완료:</strong> 추가 {result.imported}장, 중복 {result.duplicates}장, 거부 {result.rejected?.length ?? 0}장
            {result.rejected?.length > 0 && (
              <ul style={{marginTop:8,paddingLeft:20}}>
                {result.rejected.map((r:any,i:number) => (
                  <li key={i} style={{color:'#ef4444'}}>{r.name}: {r.reason}</li>
                ))}
              </ul>
            )}
          </div>
        )}
      </Panel>
    </>
  );
}
