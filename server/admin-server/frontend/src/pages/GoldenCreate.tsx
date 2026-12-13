import { useState } from 'react';
import { useNavigate } from 'react-router-dom';
import Panel from '../components/common/Panel';
import ErrorMessage from '../components/common/ErrorMessage';
import { goldenApi } from '../api/golden';

export default function GoldenCreate() {
  const [splitRatio, setSplitRatio] = useState('0.1');
  const [err, setErr] = useState('');
  const [loading, setLoading] = useState(false);
  const nav = useNavigate();

  async function bootstrap() {
    setLoading(true); setErr('');
    try {
      await goldenApi.bootstrap({ hold_out_ratio: parseFloat(splitRatio) || 0.1 });
      nav('/golden');
    } catch(e:any) { setErr(e.message); }
    finally { setLoading(false); }
  }

  return (
    <>
      <h1 style={{marginTop:0}}>Golden Set 생성</h1>
      <Panel title="">
        {err && <ErrorMessage message={err} />}
        <div style={{display:'grid',gap:12,maxWidth:480}}>
          <label>Hold-Out 비율 (0.0 ~ 1.0)<br/>
            <input type="number" step="0.01" min="0.01" max="0.5" style={{width:'100%'}} value={splitRatio} onChange={e=>setSplitRatio(e.target.value)} />
          </label>
          <p style={{color:'#64748b',fontSize:13}}>현재 학습 이미지에서 지정 비율을 무작위로 추출하여 Golden Set으로 등록합니다.</p>
          <div style={{display:'flex',gap:8}}>
            <button onClick={()=>nav('/golden')} style={{background:'#e2e8f0',color:'#172033'}}>취소</button>
            <button onClick={bootstrap} disabled={loading}>{loading?'처리 중…':'Hold-Out 분할로 생성'}</button>
          </div>
        </div>
      </Panel>
    </>
  );
}
