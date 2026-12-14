import { useState } from 'react';
import { useNavigate } from 'react-router-dom';
import { session } from '../store/session';

export default function LoginPage() {
  const [token, setToken] = useState('');
  const [error, setError] = useState('');
  const nav = useNavigate();

  function handleSubmit(e: React.FormEvent) {
    e.preventDefault();
    if (!token.trim()) { setError('토큰을 입력하세요.'); return; }
    session.setToken(token.trim());
    nav('/');
  }

  return (
    <div style={{ minHeight: '100vh', background: '#f4f6fa', display: 'flex', alignItems: 'center', justifyContent: 'center' }}>
      <div className="login-wrap">
        <h1>Healthpiard LFM Admin</h1>
        <p style={{ color: '#64748b', fontSize: 13, marginBottom: 24 }}>Bearer 토큰을 입력하여 세션을 시작합니다.</p>
        <form onSubmit={handleSubmit}>
          <div className="field">
            <label>Bearer 토큰</label>
            <input
              type="password"
              aria-label="Bearer 토큰"
              placeholder="운영자 토큰 입력..."
              value={token}
              onChange={e => { setToken(e.target.value); setError(''); }}
              autoFocus
            />
          </div>
          {error && <p style={{ color: '#e53e3e', fontSize: 13, marginBottom: 12 }}>{error}</p>}
          <button className="btn-primary" type="submit" style={{ width: '100%', padding: '11px' }}>
            로그인
          </button>
        </form>
      </div>
    </div>
  );
}
