import { useState } from 'react';
import { useNavigate } from 'react-router-dom';
import Panel from '../components/common/Panel';
import ErrorMessage from '../components/common/ErrorMessage';
import { classesApi } from '../api/classes';

export default function ClassCreate() {
  const [label, setLabel] = useState('');
  const [displayName, setDisplayName] = useState('');
  const [err, setErr] = useState('');
  const [loading, setLoading] = useState(false);
  const nav = useNavigate();

  async function submit() {
    if (!label.trim()) { setErr('레이블을 입력하세요.'); return; }
    setLoading(true); setErr('');
    try {
      await classesApi.create({ label: label.trim(), display_name: displayName.trim() || label.trim() });
      nav('/classes');
    } catch(e: any) { setErr(e.message); }
    finally { setLoading(false); }
  }

  return (
    <>
      <h1 style={{marginTop:0}}>클래스 등록</h1>
      <Panel title="">
        {err && <ErrorMessage message={err} />}
        <div style={{display:'grid',gap:12,maxWidth:480}}>
          <label>레이블 *<br/><input style={{width:'100%'}} value={label} onChange={e=>setLabel(e.target.value)} placeholder="예: kimchi_jjigae" /></label>
          <label>표시명<br/><input style={{width:'100%'}} value={displayName} onChange={e=>setDisplayName(e.target.value)} placeholder="예: 김치찌개" /></label>
          <div style={{display:'flex',gap:8}}>
            <button onClick={()=>nav('/classes')} style={{background:'#e2e8f0',color:'#172033'}}>취소</button>
            <button onClick={submit} disabled={loading}>{loading ? '처리 중…' : '등록'}</button>
          </div>
        </div>
      </Panel>
    </>
  );
}
