import { useEffect, useState } from 'react';

export default function useSearch(value: string, resetPage: (page: number) => void) {
  const [query, setQuery] = useState('');
  useEffect(() => {
    const timer = window.setTimeout(() => {
      if (query !== value) {
        resetPage(1);
        setQuery(value);
      }
    }, 300);
    return () => window.clearTimeout(timer);
  }, [value, query, resetPage]);
  return query;
}
