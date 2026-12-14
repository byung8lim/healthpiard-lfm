import { describe, expect, it, vi } from 'vitest';
import { render, screen } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import StatusBadge from './StatusBadge';
import Pagination from './Pagination';

describe('StatusBadge', () => {
  it('active → 활성 뱃지', () => {
    render(<StatusBadge status="active" />);
    expect(screen.getByText('활성')).toBeInTheDocument();
  });

  it('failed → 실패 뱃지', () => {
    render(<StatusBadge status="failed" />);
    expect(screen.getByText('실패')).toBeInTheDocument();
  });

  it('running → 실행중 뱃지', () => {
    render(<StatusBadge status="running" />);
    expect(screen.getByText('실행중')).toBeInTheDocument();
  });

  it('알 수 없는 상태 → 원본 그대로', () => {
    render(<StatusBadge status="unknown_xyz" />);
    expect(screen.getByText('unknown_xyz')).toBeInTheDocument();
  });
});

describe('Pagination', () => {
  it('총 건수와 현재 범위를 info span에 표시', () => {
    const noop = () => {};
    render(<Pagination total={100} page={2} perPage={20} onPage={noop} onPerPage={noop} />);
    // "총 100건 중 21–40" 형태
    const info = document.querySelector('.info')!;
    expect(info.textContent).toContain('100');
    expect(info.textContent).toContain('21');
  });

  it('total=0 이면 범위 0건', () => {
    const noop = () => {};
    render(<Pagination total={0} page={1} perPage={20} onPage={noop} onPerPage={noop} />);
    const info = document.querySelector('.info')!;
    expect(info.textContent).toContain('0');
  });

  it('첫 페이지에서 이전 버튼 비활성', () => {
    const noop = () => {};
    render(<Pagination total={50} page={1} perPage={20} onPage={noop} onPerPage={noop} />);
    expect(screen.getByText('이전')).toBeDisabled();
  });

  it('마지막 페이지에서 다음 버튼 비활성', () => {
    const noop = () => {};
    render(<Pagination total={20} page={1} perPage={20} onPage={noop} onPerPage={noop} />);
    expect(screen.getByText('다음')).toBeDisabled();
  });

  it('다음 버튼 클릭 시 onPage(2) 호출', async () => {
    const onPage = vi.fn();
    render(<Pagination total={100} page={1} perPage={20} onPage={onPage} onPerPage={() => {}} />);
    await userEvent.click(screen.getByText('다음'));
    expect(onPage).toHaveBeenCalledWith(2);
  });
});
