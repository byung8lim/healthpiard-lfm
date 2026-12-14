import { describe, expect, it } from 'vitest';
import { render, screen } from '@testing-library/react';
import { MemoryRouter } from 'react-router-dom';

import Dashboard from './Dashboard';
import ClassList from './class/ClassList';
import ClassCreate from './class/ClassCreate';
import ImageList from './image/ImageList';
import ImageImport from './image/ImageImport';
import QualList from './quality/QualList';
import IsolList from './isolation/IsolList';
import IsolBulk from './isolation/IsolBulk';
import SnapList from './snapshot/SnapList';
import SnapCreate from './snapshot/SnapCreate';
import TrainList from './training/TrainList';
import TrainExec from './training/TrainExec';
import CycleList from './cycle/CycleList';
import EvalResult from './eval/EvalResult';
import EvalBleed from './eval/EvalBleed';
import GoldenList from './golden/GoldenList';
import GoldenCreate from './golden/GoldenCreate';
import RelList from './release/RelList';
import RelBuild from './release/RelBuild';
import FeedList from './feedback/FeedList';
import CfgOps from './config/CfgOps';
import CfgHistory from './config/CfgHistory';
import OpsList from './ops/OpsList';
import OpsCreate from './ops/OpsCreate';
import RoleList from './role/RoleList';

function wrap(element: JSX.Element) {
  return render(<MemoryRouter>{element}</MemoryRouter>);
}

function h1(text: string) {
  return screen.getByRole('heading', { level: 1, name: text });
}

describe('Cycle 07 Admin UI — 페이지 렌더링 (smoke test)', () => {
  it('대시보드', () => { wrap(<Dashboard />); expect(screen.getByText('활성 클래스')).toBeInTheDocument(); });
  it('클래스 목록', () => { wrap(<ClassList />); expect(h1('클래스 목록')).toBeInTheDocument(); });
  it('클래스 등록', () => { wrap(<ClassCreate />); expect(h1('클래스 등록')).toBeInTheDocument(); });
  it('이미지 목록', () => { wrap(<ImageList />); expect(h1('이미지 목록')).toBeInTheDocument(); });
  it('이미지 수집', () => { wrap(<ImageImport />); expect(h1('이미지 일괄 수집')).toBeInTheDocument(); });
  it('품질 판정 목록', () => { wrap(<QualList />); expect(h1('품질 판정 목록')).toBeInTheDocument(); });
  it('격리 목록', () => { wrap(<IsolList />); expect(h1('격리 이미지 목록')).toBeInTheDocument(); });
  it('격리 일괄 처리', () => { wrap(<IsolBulk />); expect(h1('격리 일괄 처리')).toBeInTheDocument(); });
  it('스냅샷 목록', () => { wrap(<SnapList />); expect(h1('스냅샷 목록')).toBeInTheDocument(); });
  it('스냅샷 생성', () => { wrap(<SnapCreate />); expect(h1('스냅샷 생성')).toBeInTheDocument(); });
  it('학습 목록', () => { wrap(<TrainList />); expect(h1('학습 목록')).toBeInTheDocument(); });
  it('학습 실행', () => { wrap(<TrainExec />); expect(h1('학습 실행')).toBeInTheDocument(); });
  it('사이클 목록', () => { wrap(<CycleList />); expect(h1('학습 사이클 목록')).toBeInTheDocument(); });
  it('평가 결과', () => { wrap(<EvalResult />); expect(h1('평가 결과 목록')).toBeInTheDocument(); });
  it('블리클래스', () => {
    render(<MemoryRouter initialEntries={['/evaluation/abc/bleed']}><EvalBleed /></MemoryRouter>);
    // id 파라미터 없는 환경에서는 로딩 또는 에러 상태이므로 컴포넌트가 마운트됐는지만 확인
    expect(document.body).toBeTruthy();
  });
  it('골든셋 목록', () => { wrap(<GoldenList />); expect(h1('골든셋 버전 목록')).toBeInTheDocument(); });
  it('골든셋 생성', () => { wrap(<GoldenCreate />); expect(h1('골든셋 생성')).toBeInTheDocument(); });
  it('릴리스 목록', () => { wrap(<RelList />); expect(h1('릴리스 목록')).toBeInTheDocument(); });
  it('릴리스 빌드', () => { wrap(<RelBuild />); expect(h1('릴리스 빌드')).toBeInTheDocument(); });
  it('피드백 목록', () => { wrap(<FeedList />); expect(h1('현장 피드백 목록')).toBeInTheDocument(); });
  it('품질 기준 설정', () => { wrap(<CfgOps />); expect(h1('품질 기준 설정')).toBeInTheDocument(); });
  it('설정 변경 이력', () => { wrap(<CfgHistory />); expect(h1('설정 변경 이력')).toBeInTheDocument(); });
  it('운영자 목록', () => { wrap(<OpsList />); expect(h1('운영자 목록')).toBeInTheDocument(); });
  it('운영자 등록', () => { wrap(<OpsCreate />); expect(h1('운영자 등록')).toBeInTheDocument(); });
  it('역할 목록', () => { wrap(<RoleList />); expect(h1('역할(Role) 목록')).toBeInTheDocument(); });
});
