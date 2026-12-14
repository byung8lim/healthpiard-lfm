import { NavLink, Outlet, useLocation, useNavigate } from 'react-router-dom';
import { session } from '../store/session';

const TABS = [
  { label: '수집', paths: ['/classes', '/images'] },
  { label: '품질·격리', paths: ['/quality', '/isolation'] },
  { label: '스냅샷', paths: ['/snapshots'] },
  { label: '학습', paths: ['/training', '/cycles'] },
  { label: '평가', paths: ['/evaluations', '/golden'] },
  { label: '릴리스', paths: ['/releases'] },
  { label: '전체현황', paths: ['/'] },
];

export default function Layout() {
  const loc = useLocation();
  const nav = useNavigate();

  function logout() { session.clear(); nav('/login'); }

  function tabActive(paths: string[]) {
    return paths.some(p => p === '/' ? loc.pathname === '/' : loc.pathname.startsWith(p));
  }

  const screenTitle = (() => {
    const p = loc.pathname;
    if (p === '/') return '전체현황 대시보드';
    if (p.startsWith('/classes')) return '클래스 관리';
    if (p.startsWith('/images')) return '이미지 관리';
    if (p.startsWith('/quality')) return '품질 판정';
    if (p.startsWith('/isolation')) return '격리 관리';
    if (p.startsWith('/snapshots')) return '스냅샷 관리';
    if (p.startsWith('/training')) return '학습 관리';
    if (p.startsWith('/cycles')) return '학습 사이클';
    if (p.startsWith('/evaluations')) return '평가 결과';
    if (p.startsWith('/golden')) return '골든셋 관리';
    if (p.startsWith('/releases')) return '릴리스 관리';
    if (p.startsWith('/feedback')) return '현장 피드백';
    if (p.startsWith('/config')) return '운영 설정';
    if (p.startsWith('/operators')) return '운영자 관리';
    if (p.startsWith('/roles')) return '역할 관리';
    return 'LFM Admin';
  })();

  return (
    <div className="shell">
      <header className="top-header">
        <span className="logo">Healthpiard LFM Admin</span>
        <span className="screen-title">{screenTitle}</span>
        <span className="user-info" style={{ cursor: 'pointer' }} onClick={logout}>운영자 | 로그아웃</span>
      </header>
      <nav className="pipeline-nav">
        {TABS.map(t => (
          <NavLink key={t.label} to={t.paths[0]} className={tabActive(t.paths) ? 'active' : ''}>
            {t.label}
          </NavLink>
        ))}
        <NavLink to="/feedback" className={loc.pathname.startsWith('/feedback') ? 'active' : ''}>피드백</NavLink>
        <NavLink to="/config" className={loc.pathname.startsWith('/config') ? 'active' : ''}>설정</NavLink>
        <NavLink to="/operators" className={loc.pathname.startsWith('/operators') ? 'active' : ''}>운영자</NavLink>
      </nav>
      <main className="page-content">
        <Outlet />
      </main>
    </div>
  );
}
