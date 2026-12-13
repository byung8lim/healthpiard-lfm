import { useEffect, useState } from 'react';
import { useNavigate } from 'react-router-dom';
import Panel from '../components/common/Panel';
import ErrorMessage from '../components/common/ErrorMessage';
import LoadingSpinner from '../components/common/LoadingSpinner';
import { releaseApi } from '../api/release';

export default function ReleaseBuild() {
  const [runs, setRuns] = useState<any[]>([]);
  const [goldenSets, setGoldenSets] = useState<any[]>([]);
  const [runId, setRunId] = useState('');
  const [goldenId, setGoldenId] = useState('');
  const [result, setResult] = useState<any>(null);
  const [err, setErr] = useState('');
  const [loading, setLoading] = useState(false);
  const nav = useNavigate();

  useEffect(()=>{
    releaseApi.trainingRuns().then((d:any)=>setRuns(Array.isArray(d)?d:d?.items??[])).catch(()=>{});
    releaseApi.goldenVersions().then((d:any)=>setGoldenSets(Array.isArray(d)?d:d?.items??[])).catch(()=>{});
  },[]);

  async function build() {
    if (!runId) { setErr('학습 결과를 선택하세요.'); return; }
    if (!goldenId) { setErr('골든셋 버전을 선택하세요.'); return; }
    setLoading(true); setErr(''); setResult(null);
    try { setResult(await releaseApi.build({ training_run_id:runId, golden_version_id:goldenId })); }
    catch(e:any) { setErr(e.message); }
    finally { setLoading(false); }
  }

  return (
    <>
      <h1 style={{marginTop:0}}>릴리스 빌드</h1>
      <Panel title="입력">
        {err && <ErrorMessage message={err} />}
        <div style={{display:'grid',gap:12,maxWidth:520}}>
          <label>학습 결과 *<br/>
            <select style={{width:'100%',padding:8}} value={runId} onChange={e=>setRunId(e.target.value)}>
              <option value="">선택하세요</option>
              {runs.map((r:any)=><option key={r.run_id} value={r.run_id}>{r.run_id?.slice(0,16)} ({r.status ?? r.state})</option>)}
            </select>
          </label>
          <label>골든셋 버전 *<br/>
            <select style={{width:'100%',padding:8}} value={goldenId} onChange={e=>setGoldenId(e.target.value)}>
              <option value="">선택하세요</option>
              {goldenSets.map((g:any)=>{
                const gid = g.golden_version_id ?? g.version_id;
                return <option key={gid} value={gid}>{gid?.slice(0,16)} ({g.state})</option>;
              })}
            </select>
          </label>
          <div style={{display:'flex',gap:8}}>
            <button onClick={()=>nav('/releases')} style={{background:'#e2e8f0',color:'#172033'}}>취소</button>
            <button onClick={build} disabled={loading}>{loading?'처리 중…':'빌드 실행'}</button>
          </div>
        </div>
      </Panel>

      {loading && <LoadingSpinner />}
      {result && (
        <Panel title="빌드 결과" style={{marginTop:16}}>
          <div style={{display:'flex',gap:12,alignItems:'center',marginBottom:12}}>
            <strong>릴리스 ID:</strong> <span style={{fontFamily:'monospace'}}>{result.release_id}</span>
            <span style={{padding:'4px 10px',borderRadius:12,background:result.state==='released'?'#dcfce7':'#fef9c3',fontSize:13}}>{result.state}</span>
          </div>
          {result.gate_results && (
            <table style={{width:'100%',borderCollapse:'collapse',fontSize:14}}>
              <tbody>
                {result.gate_results.map((g:any,i:number)=>(
                  <tr key={i} style={{borderBottom:'1px solid #e1e6ef'}}>
                    <td style={{padding:'8px 12px',color:g.passed?'#15803d':'#dc2626',fontWeight:600}}>{g.passed?'✓':'✗'} {g.criterion_id}</td>
                    <td style={{padding:'8px 12px'}}>{g.detail}</td>
                    <td style={{padding:'8px 12px',fontWeight:600,color:g.passed?'#15803d':'#dc2626'}}>{g.passed?'PASS':'FAIL'}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          )}
        </Panel>
      )}
    </>
  );
}
