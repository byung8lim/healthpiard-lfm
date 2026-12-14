export function shortDate(value?: string | null, year = false) {
  if (!value) return '—';
  return value.replace('T', ' ').slice(year ? 0 : 5, 16);
}

export const datetime = (v?: string | null) => shortDate(v, true);

export function percent(value?: number | null) {
  return value == null ? '—' : (value * 100).toFixed(1) + '%';
}
