import { useEffect, useState } from 'react';
import { useParams, Link } from 'react-router-dom';
import Panel from '../components/common/Panel';
import LoadingSpinner from '../components/common/LoadingSpinner';
import ErrorMessage from '../components/common/ErrorMessage';
import { imagesApi } from '../api/images';

export default function ImageDetail() {
  const { id } = useParams<{id:string}>();
  const [data, setData] = useState<any>(null);
  const [err, setErr] = useState('');
  const [loading, setLoading] = useState(true);
  const [blobUrl, setBlobUrl] = useState<string | null>(null);

  useEffect(() => {
    if (!id) return;
    imagesApi.get(id)
      .then((d: any) => {
        setData(d);
        return imagesApi.getFileBlobUrl(id).catch(() => null);
      })
      .then((url) => { if (url) setBlobUrl(url); })
      .catch((e: Error) => setErr(e.message))
      .finally(() => setLoading(false));
    return () => { if (blobUrl) URL.revokeObjectURL(blobUrl); };
  }, [id]);

  if (loading) return <LoadingSpinner />;
  if (err) return <ErrorMessage message={err} />;
  if (!data) return null;

  return (
    <>
      <div style={{display:'flex',gap:12,alignItems:'center',marginBottom:16}}>
        <Link to="/images">← 목록</Link>
        <h1 style={{margin:0}}>이미지 상세</h1>
      </div>
      <div style={{display:'grid',gridTemplateColumns:'1fr 1fr',gap:16,alignItems:'start'}}>
        <Panel title="미리보기">
          <div style={{display:'flex',justifyContent:'center',padding:16,background:'#f8fafc',borderRadius:8,minHeight:200}}>
            {blobUrl
              ? <img src={blobUrl} alt={id} style={{maxWidth:'100%',maxHeight:400,objectFit:'contain',borderRadius:4}} />
              : <span style={{color:'#94a3b8',alignSelf:'center'}}>이미지 없음</span>
            }
          </div>
          {blobUrl && (
            <div style={{textAlign:'center',marginTop:8}}>
              <a href={blobUrl} download={`${id}.${data.mime_type?.split('/')[1]??'bin'}`} style={{fontSize:13,color:'#3b82f6'}}>원본 다운로드</a>
            </div>
          )}
        </Panel>
        <Panel title="이미지 정보">
          <table style={{fontSize:14,borderCollapse:'collapse',width:'100%'}}>
            {Object.entries(data).map(([k, v]: any) => (
              <tr key={k} style={{borderBottom:'1px solid #e1e6ef'}}>
                <td style={{padding:'6px 12px',color:'#64748b',whiteSpace:'nowrap'}}>{k}</td>
                <td style={{padding:'6px 12px',fontFamily:'monospace',fontSize:12,wordBreak:'break-all'}}>{JSON.stringify(v)}</td>
              </tr>
            ))}
          </table>
        </Panel>
      </div>
    </>
  );
}
