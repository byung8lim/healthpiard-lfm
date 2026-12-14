import { useEffect, useState } from 'react';
import { imagesApi } from '../../api/images';

export default function ImagePreview({ id, alt = '' }: { id: string; alt?: string }) {
  const [result, setResult] = useState<{ id: string; url?: string }>();
  useEffect(() => {
    let disposed = false;
    let url: string | undefined;
    imagesApi.getFileBlobUrl(id).then(value => {
      if (disposed) URL.revokeObjectURL(value);
      else {
        url = value;
        setResult({ id, url });
      }
    }).catch(() => { if (!disposed) setResult({ id }); });
    return () => {
      disposed = true;
      if (url) URL.revokeObjectURL(url);
    };
  }, [id]);
  return <div className="image-preview">
    {result?.id === id && (result.url
      ? <img src={result.url} alt={alt} onError={() => setResult({ id })} />
      : <span>이미지 없음</span>)}
  </div>;
}
