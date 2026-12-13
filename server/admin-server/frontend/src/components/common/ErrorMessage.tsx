export default function ErrorMessage({ message }: { message: string }) {
  return <div role="alert" style={{background:'#fff0f0',border:'1px solid #fca5a5',borderRadius:6,padding:'12px 16px',color:'#b91c1c',margin:'8px 0'}}>{message}</div>;
}
