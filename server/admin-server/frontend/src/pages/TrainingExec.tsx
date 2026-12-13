import { useEffect, useState } from 'react';
import { useNavigate } from 'react-router-dom';
import Panel from '../components/common/Panel';
import ErrorMessage from '../components/common/ErrorMessage';
import { trainingApi } from '../api/training';

const PHASE_PLANS = ['classifier_only_finetune','full_pretrain_then_integrate','incremental_class_add'];
const TRIGGER_REASONS = ['user_request','auto_cycle','scheduled'];

export default function TrainingExec() {
  const [snapshots, setSnapshots] = useState<any[]>([]);
  const [snapshotId, setSnapshotId] = useState('');
  const [configVersionId, setConfigVersionId] = useState('');
  const [phasePlan, setPhasePlan] = useState(PHASE_PLANS[0]);
  const [triggerReason, setTriggerReason] = useState(TRIGGER_REASONS[0]);
  const [err, setErr] = useState('');
  const [loading, setLoading] = useState(false);
  const nav = useNavigate();

  useEffect(()=>{
    trainingApi.snapshots({state:'frozen'}).then((d:any)=>setSnapshots(Array.isArray(d)?d:d?.items??[])).catch(()=>{});
    trainingApi.configVersions().then((d:any)=>{ if(d?.version_id) setConfigVersionId(d.version_id); }).catch(()=>{});
  },[]);

  async function submit() {
    if (!snapshotId) { setErr('데이터셋 스냅샷을 선택하세요.'); return; }
    setLoading(true); setErr('');
    try {
      const r:any = await trainingApi.create({ snapshot_id:snapshotId, config_version_id:configVersionId||undefined, phase_plan:phasePlan, trigger_reason:triggerReason });
      nav(`/training/${r.run_id}`);
    } catch(e:any) { setErr(e.message); }
    finally { setLoading(false); }
  }

  return (
    <>
      <h1 style={{marginTop:0}}>학습 실행</h1>
      <Panel title="">
        {err && <ErrorMessage message={err} />}
        <div style={{display:'grid',gap:12,maxWidth:520}}>
          <label>데이터셋 스냅샷 *<br/>
            <select style={{width:'100%',padding:8}} value={snapshotId} onChange={e=>setSnapshotId(e.target.value)}>
              <option value="">선택하세요</option>
              {snapshots.map((s:any)=><option key={s.snapshot_id} value={s.snapshot_id}>{s.snapshot_id?.slice(0,16)} ({s.state}, {s.item_count}장)</option>)}
            </select>
          </label>
          <label>설정 버전 ID<br/><input style={{width:'100%'}} value={configVersionId} onChange={e=>setConfigVersionId(e.target.value)} /></label>
          <label>학습 방식 *<br/>
            <select style={{width:'100%',padding:8}} value={phasePlan} onChange={e=>setPhasePlan(e.target.value)}>
              {PHASE_PLANS.map(p=><option key={p} value={p}>{p}</option>)}
            </select>
          </label>
          <label>트리거 사유<br/>
            <select style={{width:'100%',padding:8}} value={triggerReason} onChange={e=>setTriggerReason(e.target.value)}>
              {TRIGGER_REASONS.map(r=><option key={r} value={r}>{r}</option>)}
            </select>
          </label>
          <div style={{display:'flex',gap:8}}>
            <button onClick={()=>nav('/training')} style={{background:'#e2e8f0',color:'#172033'}}>취소</button>
            <button onClick={submit} disabled={loading}>{loading?'처리 중…':'학습 시작'}</button>
          </div>
        </div>
      </Panel>
    </>
  );
}
