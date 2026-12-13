import { useEffect, useState } from 'react';
import { useParams, Link } from 'react-router-dom';
import LoadingSpinner from '../components/common/LoadingSpinner';
import ErrorMessage from '../components/common/ErrorMessage';
import { evaluationsApi } from '../api/evaluations';

interface MatrixData { labels: string[]; matrix: number[][]; class_ids: string[]; }
interface ImagePanel { trueClass: string; predClass: string; images: any[]; nextCursor?: string; }

function cellColor(val: number, isDiag: boolean): string {
  if (isDiag) {
    const g = Math.round(80 + val * 175);
    return `rgb(0,${g},60)`;
  }
  const r = Math.round(val * 220);
  return val < 0.01 ? '#f8fafc' : `rgb(${200+r},${80-r*0.3},${80-r*0.3})`;
}

export default function EvaluationMatrix() {
  const { id } = useParams<{id:string}>();
  const [data, setData] = useState<MatrixData | null>(null);
  const [err, setErr] = useState('');
  const [mode, setMode] = useState<'rate'|'count'>('rate');
  const [panel, setPanel] = useState<ImagePanel | null>(null);
  const [panelLoading, setPanelLoading] = useState(false);

  useEffect(()=>{ if(id) evaluationsApi.matrix(id).then((d:any)=>setData(d)).catch((e:Error)=>setErr(e.message)); },[id]);

  async function selectCell(ti: number, pi: number) {
    if (!data) return;
    setPanelLoading(true);
    try {
      const r:any = await evaluationsApi.matrixImages(id!, data.class_ids[ti], data.class_ids[pi]);
      setPanel({ trueClass: data.labels[ti], predClass: data.labels[pi], images: r.items ?? r, nextCursor: r.next_cursor });
    } catch { setPanel(null); }
    finally { setPanelLoading(false); }
  }

  if (err) return <ErrorMessage message={err} />;
  if (!data) return <LoadingSpinner />;

  const { labels, matrix } = data;
  const totals = matrix.map(row => row.reduce((a,b)=>a+b,0));

  return (
    <div style={{display:'grid',gridTemplateColumns:'1fr 320px',gap:16,alignItems:'start'}}>
      <div>
        <div style={{display:'flex',gap:12,alignItems:'center',marginBottom:16}}>
          <Link to="/evaluations">← 평가 목록</Link>
          <h1 style={{margin:0,fontSize:18}}>혼동행렬</h1>
          <label style={{fontSize:13}}>
            <input type="radio" value="rate" checked={mode==='rate'} onChange={()=>setMode('rate')} /> 비율(%)
          </label>
          <label style={{fontSize:13}}>
            <input type="radio" value="count" checked={mode==='count'} onChange={()=>setMode('count')} /> 건수
          </label>
          <Link to={`/evaluations/${id}/bleed`} style={{marginLeft:'auto'}}>Bleed-Class 탐지 →</Link>
        </div>
        <div style={{overflowX:'auto'}}>
          <table style={{borderCollapse:'collapse',fontSize:11}}>
            <thead>
              <tr>
                <th style={{padding:'4px 8px',background:'#f8fafc'}}></th>
                {labels.map(l=><th key={l} style={{padding:'4px 6px',background:'#f8fafc',writingMode:'vertical-lr',transform:'rotate(180deg)',maxWidth:60,overflow:'hidden',textOverflow:'ellipsis',whiteSpace:'nowrap'}}>{l}</th>)}
              </tr>
            </thead>
            <tbody>
              {matrix.map((row,ti)=>(
                <tr key={ti}>
                  <td style={{padding:'4px 8px',background:'#f8fafc',whiteSpace:'nowrap',fontWeight:600}}>{labels[ti]}</td>
                  {row.map((val,pi)=>{
                    const rate = totals[ti] > 0 ? val/totals[ti] : 0;
                    const disp = mode==='rate' ? (rate*100).toFixed(1)+'%' : val;
                    return (
                      <td key={pi} onClick={()=>selectCell(ti,pi)}
                        style={{padding:'4px 6px',cursor:'pointer',background:cellColor(rate,ti===pi),color:rate>0.4?'white':'#172033',textAlign:'center',minWidth:40}}>
                        {disp}
                      </td>
                    );
                  })}
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </div>
      <div style={{background:'white',border:'1px solid #e1e6ef',borderRadius:10,padding:16}}>
        {panelLoading && <LoadingSpinner />}
        {panel && !panelLoading && (
          <>
            <h3 style={{margin:'0 0 8px',fontSize:14}}>
              {panel.trueClass} → {panel.predClass} ({panel.images.length}건)
            </h3>
            <div style={{display:'grid',gridTemplateColumns:'repeat(3,1fr)',gap:6}}>
              {panel.images.map((img:any,i:number)=>(
                <div key={i} style={{background:'#f8fafc',borderRadius:4,padding:4,fontSize:10,textAlign:'center'}}>
                  <div style={{width:'100%',aspectRatio:'1',background:'#dce2ec',borderRadius:2,marginBottom:2}}></div>
                  {img.image_id?.slice(0,8)}
                </div>
              ))}
            </div>
            {panel.images.length === 0 && <p style={{color:'#64748b',fontSize:13}}>이미지 없음</p>}
          </>
        )}
        {!panel && !panelLoading && <p style={{color:'#64748b',fontSize:13}}>셀을 클릭하면 문제 이미지가 표시됩니다.</p>}
      </div>
    </div>
  );
}
