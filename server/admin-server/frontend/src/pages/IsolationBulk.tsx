import { useState } from 'react';
import { useNavigate } from 'react-router-dom';
import Panel from '../components/common/Panel';
import ErrorMessage from '../components/common/ErrorMessage';
import { isolationApi } from '../api/isolation';

export default function IsolationBulk() {
  const [file, setFile] = useState<File | null>(null);
  const [result, setResult] = useState<any>(null);
  const [err, setErr] = useState('');
  const [loading, setLoading] = useState(false);
  const nav = useNavigate();

  async function submit() {
    if (!file) { setErr('파일을 선택하세요.'); return; }
    setLoading(true); setErr(''); setResult(null);
    try { setResult(await isolationApi.bulkUpload(file)); }
    catch(e:any) { setErr(e.message); }
    finally { setLoading(false); }
  }

  return (
    <>
      <h1 style={{marginTop:0}}>격리 일괄 검토</h1>
      <Panel title="">
        <p style={{color:'#64748b',fontSize:14}}>bulk_manifest JSON 파일을 업로드하여 일괄 격리 처리를 실행합니다.</p>
        {err && <ErrorMessage message={err} />}
        <div style={{display:'grid',gap:12,maxWidth:480}}>
          <label>Manifest 파일 선택 (.json)<br/>
            <input type="file" accept=".json" onChange={e=>setFile(e.target.files?.[0]??null)} />
          </label>
          <div style={{display:'flex',gap:8}}>
            <button onClick={()=>nav('/isolation')} style={{background:'#e2e8f0',color:'#172033'}}>취소</button>
            <button onClick={submit} disabled={loading}>{loading?'처리 중…':'일괄 격리 실행'}</button>
          </div>
        </div>
        {result && <pre style={{background:'#f8fafc',padding:12,borderRadius:6,fontSize:12,marginTop:12}}>{JSON.stringify(result,null,2)}</pre>}
      </Panel>
    </>
  );
}
