import { Navigate, Route, Routes } from 'react-router-dom';
import Layout from './components/Layout';
import LoginPage from './components/LoginPage';
import Dashboard from './pages/Dashboard';
import ClassList from './pages/ClassList';
import ClassCreate from './pages/ClassCreate';
import ClassDetail from './pages/ClassDetail';
import ImageImport from './pages/ImageImport';
import ImageList from './pages/ImageList';
import ImageDetail from './pages/ImageDetail';
import QualityList from './pages/QualityList';
import IsolationList from './pages/Isolation';
import IsolationDetail from './pages/IsolationDetail';
import IsolationBulk from './pages/IsolationBulk';
import SnapshotList from './pages/SnapshotList';
import SnapshotCreate from './pages/SnapshotCreate';
import SnapshotDetail from './pages/SnapshotDetail';
import TrainingList from './pages/TrainingList';
import TrainingExec from './pages/TrainingExec';
import TrainingDetail from './pages/TrainingDetail';
import CycleList from './pages/CycleList';
import CycleDetail from './pages/CycleDetail';
import EvaluationList from './pages/EvaluationList';
import EvaluationMatrix from './pages/EvaluationMatrix';
import EvaluationBleed from './pages/EvaluationBleed';
import GoldenSetList from './pages/GoldenSet';
import GoldenCreate from './pages/GoldenCreate';
import ReleaseList from './pages/Release';
import ReleaseBuild from './pages/ReleaseBuild';
import ReleaseDetail from './pages/ReleaseDetail';
import FieldFeedbackList from './pages/FieldFeedback';
import FeedbackVerify from './pages/FeedbackVerify';
import FeedbackImpact from './pages/FeedbackImpact';
import ConfigOps from './pages/ConfigOps';
import ConfigHistory from './pages/ConfigHistory';
import OperatorList from './pages/OperatorList';
import OperatorCreate from './pages/OperatorCreate';
import OperatorDetail from './pages/OperatorDetail';
import RoleList from './pages/RoleList';

export default function App() {
  return (
    <Routes>
      <Route path="/login" element={<LoginPage />} />
      <Route element={<Layout />}>
        <Route path="/" element={<Dashboard />} />
        <Route path="/classes" element={<ClassList />} />
        <Route path="/classes/new" element={<ClassCreate />} />
        <Route path="/classes/:id" element={<ClassDetail />} />
        <Route path="/images/import" element={<ImageImport />} />
        <Route path="/images" element={<ImageList />} />
        <Route path="/images/:id" element={<ImageDetail />} />
        <Route path="/quality" element={<QualityList />} />
        <Route path="/isolation" element={<IsolationList />} />
        <Route path="/isolation/bulk" element={<IsolationBulk />} />
        <Route path="/isolation/:id" element={<IsolationDetail />} />
        <Route path="/snapshots" element={<SnapshotList />} />
        <Route path="/snapshots/new" element={<SnapshotCreate />} />
        <Route path="/snapshots/:id" element={<SnapshotDetail />} />
        <Route path="/training" element={<TrainingList />} />
        <Route path="/training/new" element={<TrainingExec />} />
        <Route path="/training/:id" element={<TrainingDetail />} />
        <Route path="/cycles" element={<CycleList />} />
        <Route path="/cycles/:id" element={<CycleDetail />} />
        <Route path="/evaluations" element={<EvaluationList />} />
        <Route path="/evaluations/:id/matrix" element={<EvaluationMatrix />} />
        <Route path="/evaluations/:id/bleed" element={<EvaluationBleed />} />
        <Route path="/golden" element={<GoldenSetList />} />
        <Route path="/golden/new" element={<GoldenCreate />} />
        <Route path="/releases" element={<ReleaseList />} />
        <Route path="/releases/build" element={<ReleaseBuild />} />
        <Route path="/releases/:id" element={<ReleaseDetail />} />
        <Route path="/feedback" element={<FieldFeedbackList />} />
        <Route path="/feedback/impact" element={<FeedbackImpact />} />
        <Route path="/feedback/:id/verify" element={<FeedbackVerify />} />
        <Route path="/config" element={<ConfigOps />} />
        <Route path="/config/history" element={<ConfigHistory />} />
        <Route path="/operators" element={<OperatorList />} />
        <Route path="/operators/new" element={<OperatorCreate />} />
        <Route path="/operators/:id" element={<OperatorDetail />} />
        <Route path="/roles" element={<RoleList />} />
      </Route>
      <Route path="*" element={<Navigate to="/" replace />} />
    </Routes>
  );
}
