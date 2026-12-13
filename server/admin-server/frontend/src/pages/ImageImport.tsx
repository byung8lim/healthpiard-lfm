import { useState } from 'react';
import Panel from '../components/common/Panel';
import ErrorMessage from '../components/common/ErrorMessage';
import { imagesApi } from '../api/images';

export default function ImageImport() {
  const [classVersionId, setClassVersionId] = useState('');
  const [files, setFiles] = useState<FileList | null>(null);
  const [result, setResult] = useState<any>(null);
  const [err, setErr] = useState('');
  const [loading, setLoading] = useState(false);

  async function submit() {
    if (!classVersionId.trim()) { setErr('클래스 버전 ID를 입력하세요.'); return; }
    if (!files || files.length === 0) { setErr('파일을 선택하세요.'); return; }
    setLoading(true); setErr(''); setResult(null);
    try {
      const r = await imagesApi.import(classVersionId.trim(), Array.from(files));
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
          <label>클래스 버전 ID *<br/>
            <input style={{width:'100%'}} value={classVersionId} onChange={e=>setClassVersionId(e.target.value)} placeholder="class_version_id (UUID)" />
          </label>
          <label>이미지 파일 선택 *<br/>
            <input type="file" multiple accept="image/*" onChange={e=>setFiles(e.target.files)} />
          </label>
          <button onClick={submit} disabled={loading}>{loading?'업로드 중…':'Import 실행'}</button>
        </div>
        {result && (
          <div style={{marginTop:16,padding:12,background:'#f0fdf4',borderRadius:6,fontSize:14}}>
            <strong>결과:</strong> imported={result.imported}, duplicates={result.duplicates}, rejected={result.rejected?.length ?? 0}
          </div>
        )}
      </Panel>
    </>
  );
}
