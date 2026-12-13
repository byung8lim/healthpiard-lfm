import { useState } from 'react';
import { useNavigate } from 'react-router-dom';
import Panel from '../components/common/Panel';
import ErrorMessage from '../components/common/ErrorMessage';
import { operatorsApi } from '../api/operators';

export default function OperatorCreate() {
  const [email, setEmail] = useState('');
  const [displayName, setDisplayName] = useState('');
  const [err, setErr] = useState('');
  const [loading, setLoading] = useState(false);
  const nav = useNavigate();

  async function submit() {
    if (!email.trim()) { setErr('이메일을 입력하세요.'); return; }
    setLoading(true); setErr('');
    try {
      await operatorsApi.create({ email: email.trim(), display_name: displayName.trim() || undefined });
      nav('/operators');
    } catch(e:any) { setErr(e.message); }
    finally { setLoading(false); }
  }

  return (
    <>
      <h1 style={{marginTop:0}}>운영자 등록</h1>
      <Panel title="">
        {err && <ErrorMessage message={err} />}
        <div style={{display:'grid',gap:12,maxWidth:480}}>
          <label>이메일 *<br/><input type="email" style={{width:'100%'}} value={email} onChange={e=>setEmail(e.target.value)} /></label>
          <label>표시명<br/><input style={{width:'100%'}} value={displayName} onChange={e=>setDisplayName(e.target.value)} /></label>
          <div style={{display:'flex',gap:8}}>
            <button onClick={()=>nav('/operators')} style={{background:'#e2e8f0',color:'#172033'}}>취소</button>
            <button onClick={submit} disabled={loading}>{loading?'처리 중…':'등록'}</button>
          </div>
        </div>
      </Panel>
    </>
  );
}
