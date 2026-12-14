import { useEffect, useState } from 'react';
import { Outlet } from 'react-router-dom';
import PipelineNav from './layout/PipelineNav';
import { operatorsApi } from '../api/operators';

interface HeaderData {
  operator?: { display_name?: string; role?: string };
  pipeline_statuses?: Record<string, string>;
}

export default function Layout() {
  const [data, setData] = useState<HeaderData>();
  useEffect(() => {
    let current = true;
    operatorsApi.dashboard().then(response => {
      if (current) setData(response as HeaderData);
    }).catch(() => {});
    return () => { current = false; };
  }, []);
  const identity = [data?.operator?.display_name, data?.operator?.role].filter(Boolean).join(' | ');
  return <div className="shell">
    <PipelineNav identity={identity} statuses={data?.pipeline_statuses} />
    <main><Outlet context={data} /></main>
  </div>;
}
