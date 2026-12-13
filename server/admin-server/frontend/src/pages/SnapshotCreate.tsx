import { useState } from 'react';
import { useNavigate } from 'react-router-dom';
import Panel from '../components/common/Panel';
import ErrorMessage from '../components/common/ErrorMessage';
import { snapshotsApi } from '../api/snapshots';

export default function SnapshotCreate() {
  const [configVersionId, setConfigVersionId] = useState('');
  const [splitSeed, setSplitSeed] = useState('42');
  const [err, setErr] = useState('');
  const [loading, setLoading] = useState(false);
  const nav = useNavigate();

  async function submit() {
    setLoading(true); setErr('');
    try {
      await snapshotsApi.create({ config_version_id: configVersionId.trim() || undefined, split_seed: parseInt(splitSeed)||42 });
      nav('/snapshots');
    } catch(e:any) { setErr(e.message); }
    finally { setLoading(false); }
  }

  return (
    <>
      <h1 style={{marginTop:0}}>스냅샷 생성</h1>
      <Panel title="">
        {err && <ErrorMessage message={err} />}
        <div style={{display:'grid',gap:12,maxWidth:480}}>
          <label>설정 버전 ID (선택)<br/><input style={{width:'100%'}} value={configVersionId} onChange={e=>setConfigVersionId(e.target.value)} placeholder="config_version_id" /></label>
          <label>분할 시드<br/><input type="number" style={{width:'100%'}} value={splitSeed} onChange={e=>setSplitSeed(e.target.value)} /></label>
          <div style={{display:'flex',gap:8}}>
            <button onClick={()=>nav('/snapshots')} style={{background:'#e2e8f0',color:'#172033'}}>취소</button>
            <button onClick={submit} disabled={loading}>{loading?'처리 중…':'생성'}</button>
          </div>
        </div>
      </Panel>
    </>
  );
}
