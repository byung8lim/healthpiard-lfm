import { describe, expect, it } from 'vitest';
import { render, screen } from '@testing-library/react';
import Dashboard from './Dashboard'; import FieldFeedback from './FieldFeedback'; import Isolation from './Isolation'; import GoldenSet from './GoldenSet'; import Release from './Release';
describe('core admin pages',()=>{it('renders all five page headers',()=>{for(const [Page,title] of [[Dashboard,'대시보드'],[FieldFeedback,'현장 피드백 맹검 검증'],[Isolation,'격리 데이터 검토'],[GoldenSet,'Golden Set 관리'],[Release,'모델 릴리스']] as const){const {unmount}=render(<Page/>);expect(screen.getByRole('heading',{name:title})).toBeTruthy();unmount();}});});
