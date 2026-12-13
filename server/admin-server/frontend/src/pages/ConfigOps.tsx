import { useEffect, useState } from 'react';
import { useNavigate } from 'react-router-dom';
import Panel from '../components/common/Panel';
import LoadingSpinner from '../components/common/LoadingSpinner';
import ErrorMessage from '../components/common/ErrorMessage';
import { configApi } from '../api/config';

interface Field { key: string; label: string; uiMin: number; uiMax: number; float?: boolean; }
const RELEASE_FIELDS: Field[] = [
  { key:'min_class_accuracy', label:'클래스별 최소 릴리스 정확도 (%)', uiMin:0, uiMax:100, float:true },
  { key:'min_release_class_count', label:'최소 릴리스 클래스 수', uiMin:1, uiMax:100 },
  { key:'max_tflite_accuracy_drop', label:'TFLite 최대 허용 하락폭 (%p)', uiMin:0, uiMax:20, float:true },
  { key:'min_images_per_class', label:'클래스별 최소 학습 이미지 수', uiMin:1, uiMax:10000 },
];
const TRAIN_FIELDS: Field[] = [
  { key:'target_accuracy', label:'학습 목표 정확도 (%)', uiMin:0, uiMax:100, float:true },
  { key:'min_class_count', label:'최소 릴리스 클래스 수', uiMin:1, uiMax:100 },
];

function toUi(val: number, f: Field) { return f.float ? +(val*100).toFixed(2) : val; }
function toApi(val: number, f: Field) { return f.float ? val/100 : val; }

export default function ConfigOps() {
  const [releaseData, setReleaseData] = useState<any>(null);
  const [trainData, setTrainData] = useState<any>(null);
  const [form, setForm] = useState<Record<string,number>>({});
  const [err, setErr] = useState('');
  const [msg, setMsg] = useState('');
  const [loading, setLoading] = useState(true);
  const nav = useNavigate();

  useEffect(()=>{
    Promise.all([configApi.getRelease(), configApi.getTraining()])
      .then(([r,t]:any)=>{
        setReleaseData(r); setTrainData(t);
        const vals: Record<string,number> = {};
        [...RELEASE_FIELDS,...TRAIN_FIELDS].forEach(f=>{
          const raw = (r?.values?.[f.key] ?? t?.values?.[f.key]);
          if (raw != null) vals[f.key] = toUi(raw, f);
        });
        setForm(vals); setLoading(false);
      })
      .catch((e:Error)=>{ setErr(e.message); setLoading(false); });
  },[]);

  async function save() {
    setLoading(true); setErr(''); setMsg('');
    try {
      const rv: Record<string,number> = {};
      RELEASE_FIELDS.forEach(f=>{ if(form[f.key]!=null) rv[f.key]=toApi(form[f.key],f); });
      const tv: Record<string,number> = {};
      TRAIN_FIELDS.forEach(f=>{ if(form[f.key]!=null) tv[f.key]=toApi(form[f.key],f); });
      await configApi.putRelease(releaseData?.version_id ?? null, rv);
      if (Object.keys(tv).length) await configApi.putTraining(trainData?.version_id ?? null, tv);
      setMsg('설정이 저장됐습니다.');
    } catch(e:any) { setErr(e.message); }
    finally { setLoading(false); }
  }

  if (loading) return <LoadingSpinner />;
  if (err && !releaseData) return <ErrorMessage message={err} />;
  return (
    <>
      <div style={{display:'flex',justifyContent:'space-between',alignItems:'center',marginBottom:16}}>
        <h1 style={{margin:0}}>운영 설정</h1>
        <button onClick={()=>nav('/config/history')} style={{background:'#e2e8f0',color:'#172033'}}>변경 이력 →</button>
      </div>
      {err && <ErrorMessage message={err} />}
      {msg && <div style={{background:'#f0fdf4',padding:'10px 14px',borderRadius:6,marginBottom:12,fontSize:14}}>{msg}</div>}

      <Panel title="릴리스 기준" style={{marginBottom:16}}>
        <div style={{display:'grid',gap:12,maxWidth:480}}>
          {RELEASE_FIELDS.map(f=>(
            <label key={f.key}>{f.label} ({f.uiMin}~{f.uiMax})<br/>
              <input type="number" min={f.uiMin} max={f.uiMax} step={f.float?0.1:1} style={{width:'100%'}}
                value={form[f.key] ?? ''} onChange={e=>setForm(p=>({...p,[f.key]:+e.target.value}))} />
            </label>
          ))}
        </div>
      </Panel>

      <Panel title="학습 조건" style={{marginBottom:16}}>
        <div style={{display:'grid',gap:12,maxWidth:480}}>
          {TRAIN_FIELDS.map(f=>(
            <label key={f.key}>{f.label} ({f.uiMin}~{f.uiMax})<br/>
              <input type="number" min={f.uiMin} max={f.uiMax} step={f.float?0.1:1} style={{width:'100%'}}
                value={form[f.key] ?? ''} onChange={e=>setForm(p=>({...p,[f.key]:+e.target.value}))} />
            </label>
          ))}
        </div>
      </Panel>

      <div style={{display:'flex',gap:8}}>
        <button onClick={()=>nav('/')} style={{background:'#e2e8f0',color:'#172033'}}>취소</button>
        <button onClick={save} disabled={loading}>{loading?'저장 중…':'설정 저장'}</button>
      </div>
    </>
  );
}
