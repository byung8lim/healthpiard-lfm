import { Navigate, Route, Routes } from 'react-router-dom';
import Layout from './components/Layout';
import LoginPage from './components/LoginPage';
import Dashboard from './pages/Dashboard';

// 클래스
import ClassList from './pages/class/ClassList';
import ClassDetail from './pages/class/ClassDetail';
import ClassCreate from './pages/class/ClassCreate';

// 이미지
import ImageList from './pages/image/ImageList';
import ImageDetail from './pages/image/ImageDetail';
import ImageImport from './pages/image/ImageImport';

// 품질
import QualList from './pages/quality/QualList';

// 격리
import IsolList from './pages/isolation/IsolList';
import IsolDetail from './pages/isolation/IsolDetail';
import IsolBulk from './pages/isolation/IsolBulk';

// 스냅샷
import SnapList from './pages/snapshot/SnapList';
import SnapCreate from './pages/snapshot/SnapCreate';
import SnapDetail from './pages/snapshot/SnapDetail';

// 학습
import TrainList from './pages/training/TrainList';
import TrainExec from './pages/training/TrainExec';
import TrainDetail from './pages/training/TrainDetail';

// 사이클
import CycleList from './pages/cycle/CycleList';
import CycleDetail from './pages/cycle/CycleDetail';

// 평가
import EvalResult from './pages/eval/EvalResult';
import EvalMatrix from './pages/eval/EvalMatrix';
import EvalBleed from './pages/eval/EvalBleed';

// 골든셋
import GoldenList from './pages/golden/GoldenList';
import GoldenCreate from './pages/golden/GoldenCreate';

// 릴리스
import RelList from './pages/release/RelList';
import RelBuild from './pages/release/RelBuild';
import RelDetail from './pages/release/RelDetail';

// 피드백
import FeedList from './pages/feedback/FeedList';
import FeedVerify from './pages/feedback/FeedVerify';
import FeedImpact from './pages/feedback/FeedImpact';

// 설정
import CfgOps from './pages/config/CfgOps';
import CfgHistory from './pages/config/CfgHistory';

// 운영자
import OpsList from './pages/ops/OpsList';
import OpsCreate from './pages/ops/OpsCreate';
import OpsDetail from './pages/ops/OpsDetail';

// 역할
import RoleList from './pages/role/RoleList';

export default function App() {
  return (
    <Routes>
      <Route path="/login" element={<LoginPage />} />
      <Route element={<Layout />}>
        <Route path="/" element={<Dashboard />} />

        {/* 클래스 */}
        <Route path="/classes" element={<ClassList />} />
        <Route path="/classes/new" element={<ClassCreate />} />
        <Route path="/classes/:id" element={<ClassDetail />} />

        {/* 이미지 */}
        <Route path="/images" element={<ImageList />} />
        <Route path="/images/import" element={<ImageImport />} />
        <Route path="/images/:id" element={<ImageDetail />} />

        {/* 품질 */}
        <Route path="/quality" element={<QualList />} />

        {/* 격리 */}
        <Route path="/isolation" element={<IsolList />} />
        <Route path="/isolation/bulk" element={<IsolBulk />} />
        <Route path="/isolation/:id" element={<IsolDetail />} />

        {/* 스냅샷 */}
        <Route path="/snapshots" element={<SnapList />} />
        <Route path="/snapshots/new" element={<SnapCreate />} />
        <Route path="/snapshots/:id" element={<SnapDetail />} />

        {/* 학습 */}
        <Route path="/training" element={<TrainList />} />
        <Route path="/training/new" element={<TrainExec />} />
        <Route path="/training/:id" element={<TrainDetail />} />

        {/* 사이클 */}
        <Route path="/cycles" element={<CycleList />} />
        <Route path="/cycles/:id" element={<CycleDetail />} />

        {/* 평가 */}
        <Route path="/evaluation" element={<EvalResult />} />
        <Route path="/evaluation/matrix" element={<EvalMatrix />} />
        <Route path="/evaluation/bleed" element={<EvalBleed />} />

        {/* 골든셋 */}
        <Route path="/golden" element={<GoldenList />} />
        <Route path="/golden/new" element={<GoldenCreate />} />

        {/* 릴리스 */}
        <Route path="/release" element={<RelList />} />
        <Route path="/release/build" element={<RelBuild />} />
        <Route path="/release/:id" element={<RelDetail />} />

        {/* 피드백 */}
        <Route path="/feedback" element={<FeedList />} />
        <Route path="/feedback/:id/verify" element={<FeedVerify />} />
        <Route path="/feedback/:id/impact" element={<FeedImpact />} />

        {/* 설정 */}
        <Route path="/config" element={<CfgOps />} />
        <Route path="/config/history" element={<CfgHistory />} />

        {/* 운영자 */}
        <Route path="/operators" element={<OpsList />} />
        <Route path="/operators/new" element={<OpsCreate />} />
        <Route path="/operators/:id" element={<OpsDetail />} />

        {/* 역할 */}
        <Route path="/roles" element={<RoleList />} />
      </Route>
      <Route path="*" element={<Navigate to="/" replace />} />
    </Routes>
  );
}
