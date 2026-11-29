import { NavLink, Outlet } from 'react-router-dom';
const links = [['/','대시보드'],['/feedback','현장 피드백'],['/isolation','격리 검토'],['/golden','Golden Set'],['/release','릴리스']];
export default function Layout() { return <div className="shell"><aside><h1>Healthpiard</h1><nav>{links.map(([to,label])=><NavLink key={to} to={to}>{label}</NavLink>)}</nav></aside><main><header>운영 콘솔</header><Outlet /></main></div>; }
