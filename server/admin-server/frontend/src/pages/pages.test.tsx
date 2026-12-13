import { describe, expect, it, vi, beforeEach } from 'vitest';
import { render, screen, waitFor } from '@testing-library/react';
import { MemoryRouter } from 'react-router-dom';

vi.mock('../api/operators', () => ({ operatorsApi: { dashboard: () => Promise.resolve({}), list: () => Promise.resolve([]), roles: () => Promise.resolve([]) } }));
vi.mock('../api/classes', () => ({ classesApi: { list: () => Promise.resolve([]) } }));
vi.mock('../api/images', () => ({ imagesApi: { list: () => Promise.resolve([]), import: () => Promise.resolve({}), qualityList: () => Promise.resolve([]) } }));
vi.mock('../api/isolation', () => ({ isolationApi: { list: () => Promise.resolve([]), bulkUpload: () => Promise.resolve({}) } }));
vi.mock('../api/snapshots', () => ({ snapshotsApi: { list: () => Promise.resolve([]), get: () => Promise.resolve({}) } }));
vi.mock('../api/training', () => ({ trainingApi: { list: () => Promise.resolve([]), snapshots: () => Promise.resolve([]), configVersions: () => Promise.resolve({}) } }));
vi.mock('../api/cycle', () => ({ cycleApi: { list: () => Promise.resolve([]) } }));
vi.mock('../api/evaluations', () => ({ evaluationsApi: { list: () => Promise.resolve([]) } }));
vi.mock('../api/golden', () => ({ goldenApi: { list: () => Promise.resolve([]) } }));
vi.mock('../api/release', () => ({ releaseApi: { list: () => Promise.resolve([]), trainingRuns: () => Promise.resolve([]), goldenVersions: () => Promise.resolve([]) } }));
vi.mock('../api/field_feedback', () => ({ feedbackApi: { list: () => Promise.resolve([]), impact: () => Promise.resolve([]) } }));
vi.mock('../api/config', () => ({ configApi: { getRelease: () => Promise.resolve({values:{}}), getTraining: () => Promise.resolve({values:{}}), history: () => Promise.resolve([]) } }));

function wrap(element: React.ReactElement) {
  return render(<MemoryRouter>{element}</MemoryRouter>);
}

import Dashboard from './Dashboard';
import ClassList from './ClassList';
import ImageList from './ImageList';
import QualityList from './QualityList';
import IsolationList from './Isolation';
import SnapshotList from './SnapshotList';
import TrainingList from './TrainingList';
import CycleList from './CycleList';
import EvaluationList from './EvaluationList';
import GoldenSetList from './GoldenSet';
import ReleaseList from './Release';
import FieldFeedbackList from './FieldFeedback';
import FeedbackImpact from './FeedbackImpact';
import ConfigOps from './ConfigOps';
import ConfigHistory from './ConfigHistory';
import OperatorList from './OperatorList';
import RoleList from './RoleList';

describe('admin pages render (smoke test)', () => {
  beforeEach(() => { vi.clearAllMocks(); });

  const cases: [() => React.ReactElement, string][] = [
    [()=><Dashboard />, '대시보드'],
    [()=><ClassList />, '클래스 목록'],
    [()=><ImageList />, '이미지 목록'],
    [()=><QualityList />, '품질 검정 목록'],
    [()=><IsolationList />, '격리 이미지 목록'],
    [()=><SnapshotList />, '스냅샷 목록'],
    [()=><TrainingList />, '학습 목록'],
    [()=><CycleList />, '자동 반복 학습 목록'],
    [()=><EvaluationList />, '평가 결과 목록'],
    [()=><GoldenSetList />, 'Golden Set 버전 목록'],
    [()=><ReleaseList />, '릴리스 목록'],
    [()=><FieldFeedbackList />, '현장 피드백 목록'],
    [()=><FeedbackImpact />, '영향 분석 보고서'],
    [()=><ConfigOps />, '운영 설정'],
    [()=><ConfigHistory />, '설정 변경 이력'],
    [()=><OperatorList />, '운영자 목록'],
    [()=><RoleList />, '역할 목록'],
  ];

  it.each(cases)('renders %#', async (factory, title) => {
    const { unmount } = wrap(factory());
    await waitFor(() => {
      expect(screen.getByRole('heading', { name: title })).toBeTruthy();
    }, { timeout: 3000 });
    unmount();
  });
});
