import { Navigate, Route, Routes } from 'react-router-dom';
import Layout from './components/Layout';
import LoginPage from './components/LoginPage';
import Dashboard from './pages/Dashboard';
import FieldFeedback from './pages/FieldFeedback';
import Isolation from './pages/Isolation';
import GoldenSet from './pages/GoldenSet';
import Release from './pages/Release';
export default function App() { return <Routes><Route path="/login" element={<LoginPage />} /><Route element={<Layout />}><Route path="/" element={<Dashboard />} /><Route path="/feedback" element={<FieldFeedback />} /><Route path="/isolation" element={<Isolation />} /><Route path="/golden" element={<GoldenSet />} /><Route path="/release" element={<Release />} /></Route><Route path="*" element={<Navigate to="/" replace />} /></Routes>; }
