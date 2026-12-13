import { useEffect, useState } from 'react';
import { useParams, Link, useNavigate } from 'react-router-dom';
import Panel from '../components/common/Panel';
import LoadingSpinner from '../components/common/LoadingSpinner';
import ErrorMessage from '../components/common/ErrorMessage';
import { feedbackApi } from '../api/field_feedback';

export default function FeedbackVerify() {
  const { id } = useParams<{id:string}>();
  const [data, setData] = useState<any>(null);
  const [verdict, setVerdict] = useState('correct');
  const [correctedLabel, setCorrectedLabel] = useState('');
  const [err, setErr] = useState('');
  const [loading, setLoading] = useState(false);
  const nav = useNavigate();

  useEffect(()=>{ if(id) feedbackApi.forVerification(id).then((d:any)=>setData(d)).catch((e:Error)=>setErr(e.message)); },[id]);

  async function submit() {
    setLoading(true); setErr('');
    try {
      await feedbackApi.submit(id!, { verdict, corrected_label: verdict==='wrong' ? correctedLabel : undefined });
      nav('/feedback');
    } catch(e:any) { setErr(e.message); }
    finally { setLoading(false); }
  }

  if (err) return <ErrorMessage message={err} />;
  if (!data) return <LoadingSpinner />;
  return (
    <>
      <div style={{display:'flex',gap:12,alignItems:'center',marginBottom:16}}>
        <Link to="/feedback">← 목록</Link>
        <h1 style={{margin:0}}>피드백 검증</h1>
      </div>
      <Panel title="피드백 정보" style={{marginBottom:16}}>
        <div style={{fontSize:14,display:'grid',gap:4}}>
          <div><span style={{color:'#64748b'}}>예측:</span> <strong>{data.predicted_label ?? '—'}</strong></div>
          <div><span style={{color:'#64748b'}}>수집일:</span> {data.created_at?.slice(0,19) ?? '—'}</div>
        </div>
      </Panel>
      <Panel title="검증 입력">
        {err && <ErrorMessage message={err} />}
        <div style={{display:'grid',gap:12,maxWidth:400}}>
          <label>판정<br/>
            <select style={{width:'100%',padding:8}} value={verdict} onChange={e=>setVerdict(e.target.value)}>
              <option value="correct">올바른 예측</option>
              <option value="wrong">오예측</option>
              <option value="ambiguous">판단 불가</option>
            </select>
          </label>
          {verdict==='wrong' && (
            <label>올바른 레이블<br/><input style={{width:'100%'}} value={correctedLabel} onChange={e=>setCorrectedLabel(e.target.value)} placeholder="실제 클래스 레이블" /></label>
          )}
          <div style={{display:'flex',gap:8}}>
            <button onClick={()=>nav('/feedback')} style={{background:'#e2e8f0',color:'#172033'}}>취소</button>
            <button onClick={submit} disabled={loading}>{loading?'처리 중…':'검증 제출'}</button>
          </div>
        </div>
      </Panel>
    </>
  );
}
