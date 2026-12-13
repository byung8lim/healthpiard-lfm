import { NavLink, Outlet } from 'react-router-dom';

const NAV = [
  { to:'/', label:'대시보드', exact:true },
  { to:'/classes', label:'클래스' },
  { to:'/images', label:'이미지' },
  { to:'/quality', label:'품질 검정' },
  { to:'/isolation', label:'격리 관리' },
  { to:'/snapshots', label:'스냅샷' },
  { to:'/training', label:'학습' },
  { to:'/cycles', label:'자동 사이클' },
  { to:'/evaluations', label:'모델 평가' },
  { to:'/golden', label:'Golden Set' },
  { to:'/releases', label:'릴리스' },
  { to:'/feedback', label:'현장 피드백' },
  { to:'/config', label:'운영 설정' },
  { to:'/operators', label:'운영자' },
  { to:'/roles', label:'역할' },
];

export default function Layout() {
  return (
    <div className="shell">
      <aside>
        <h1 style={{fontSize:16,margin:0,padding:'0 0 8px',borderBottom:'1px solid #29466c'}}>Healthpiard</h1>
        <nav>
          {NAV.map(({to,label,exact})=>(
            <NavLink key={to} to={to} end={exact}>{label}</NavLink>
          ))}
        </nav>
      </aside>
      <main><Outlet /></main>
    </div>
  );
}
