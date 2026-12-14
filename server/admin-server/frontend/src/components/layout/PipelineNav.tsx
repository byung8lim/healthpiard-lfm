import { Fragment } from 'react';
import { Link, matchPath, useLocation } from 'react-router-dom';
import StatusBadge from '../common/StatusBadge';

const stages = [
  ['수집', '/classes', '/images'],
  ['품질·격리', '/quality', '/isolation'],
  ['스냅샷', '/snapshots'],
  ['학습', '/training', '/cycles'],
  ['평가', '/evaluations', '/golden'],
  ['릴리스', '/releases'],
  ['전체현황', '/', '/feedback', '/config', '/operators', '/roles'],
];

const titles = {
  '/': '대시보드',
  '/classes': '클래스 목록', '/classes/new': '클래스 등록', '/classes/:id': '클래스 상세',
  '/images': '이미지 목록', '/images/import': '이미지 수집', '/images/:id': '이미지 상세',
  '/quality': '품질 판정', '/isolation': '격리 목록', '/isolation/bulk': '격리 일괄 처리', '/isolation/:id': '격리 상세',
  '/snapshots': '스냅샷 목록', '/snapshots/new': '스냅샷 생성', '/snapshots/:id': '스냅샷 상세',
  '/training': '학습 목록', '/training/new': '학습 실행', '/training/:id': '학습 상세',
  '/cycles': '학습 사이클 목록', '/cycles/:id': '학습 사이클 상세',
  '/evaluations': '평가 결과', '/evaluations/:id/matrix': '혼동 행렬', '/evaluations/:id/bleed': '블리-클래스 분석',
  '/golden': '골든셋 목록', '/golden/new': '골든셋 생성',
  '/releases': '릴리스 목록', '/releases/build': '릴리스 빌드', '/releases/:id': '릴리스 상세',
  '/feedback': '피드백 목록', '/feedback/impact': '피드백 영향 분석', '/feedback/:id/verify': '피드백 검증',
  '/config': '운영 설정', '/config/history': '설정 변경 이력',
  '/operators': '운영자 목록', '/operators/new': '운영자 등록', '/operators/:id': '운영자 상세', '/roles': '역할 관리',
};

interface Props {
  identity?: string;
  statuses?: Record<string, string>;
}

export default function PipelineNav({ identity, statuses }: Props) {
  const { pathname } = useLocation();
  const title = Object.entries(titles).find(([path]) => matchPath(path, pathname))?.[1];
  const activeStage = stages.find(([, ...paths]) => paths.some(path => matchPath({
    path, end: path === '/',
  }, pathname)));

  return <div className="pipeline">
    <header className="pipeline-header">
      <Link to="/">Healthpiard LFM Admin</Link>
      <span>{title}</span>
      <span>{identity || '운영자 정보 없음'}</span>
    </header>
    <nav className="pipeline-stages" aria-label="파이프라인">
      {stages.map((stage, index) => {
        const [label, to] = stage;
        return <Fragment key={to}>
          {index > 0 && <span aria-hidden="true">›</span>}
          <Link to={to} aria-current={stage === activeStage ? 'location' : undefined}>
            {label}{statuses?.[to] && <StatusBadge status={statuses[to]} />}
          </Link>
        </Fragment>;
      })}
    </nav>
    {activeStage && activeStage.length > 2 && (
      <nav className="pipeline-links" aria-label="단계별 화면">
        {activeStage.slice(1).map(path => <Link key={path} to={path}>{titles[path as keyof typeof titles]}</Link>)}
      </nav>
    )}
  </div>;
}
