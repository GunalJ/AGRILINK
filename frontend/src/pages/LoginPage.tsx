import React, { useState } from 'react';
import { useNavigate } from 'react-router-dom';
import { api } from '../services/api';
import { UserToken } from '../types';

interface Props {
  onAuthSuccess: (tok: UserToken) => void;
}

export const LoginPage: React.FC<Props> = ({ onAuthSuccess }) => {
  const [mode, setMode] = useState<'login' | 'register'>('login');
  const [email, setEmail] = useState('ramesh.farmer@agrilink.in');
  const [password, setPassword] = useState('Farmer@123');
  const [fullName, setFullName] = useState('');
  const [role, setRole] = useState('farmer');
  const [district, setDistrict] = useState('Nashik');
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState('');
  const navigate = useNavigate();

  const submit = async (e: React.FormEvent) => {
    e.preventDefault();
    setLoading(true);
    setError('');
    try {
      const data =
        mode === 'login'
          ? ((await api.login(email, password)) as UserToken)
          : ((await api.register({ email, password, full_name: fullName, role, district })) as UserToken);
      localStorage.setItem('agrilink_token', data.access_token);
      localStorage.setItem('agrilink_email', data.email);
      localStorage.setItem('agrilink_role', data.role);
      onAuthSuccess(data);
      navigate('/');
    } catch (err: unknown) {
      setError(err instanceof Error ? err.message : 'Authentication failed');
    } finally {
      setLoading(false);
    }
  };

  return (
    <div style={{ maxWidth: 460, margin: '40px auto' }} className="card">
      <h2 className="page-title">{mode === 'login' ? 'Sign In to AgriLink' : 'Create AgriLink Account'}</h2>
      <p className="page-sub">Demo Farmer: ramesh.farmer@agrilink.in / Farmer@123</p>
      {error && <div className="alert-box alert-error">{error}</div>}
      <form onSubmit={submit} className="grid" style={{ marginTop: 14 }}>
        {mode === 'register' && (
          <>
            <div>
              <label>Full Name / Organization</label>
              <input value={fullName} onChange={(e) => setFullName(e.target.value)} required />
            </div>
            <div className="form-grid">
              <div>
                <label>Role</label>
                <select value={role} onChange={(e) => setRole(e.target.value)}>
                  <option value="farmer">Farmer</option>
                  <option value="fpo">FPO</option>
                  <option value="buyer">Buyer</option>
                  <option value="logistics">Logistics</option>
                  <option value="lender">Lender</option>
                </select>
              </div>
              <div>
                <label>District</label>
                <input value={district} onChange={(e) => setDistrict(e.target.value)} />
              </div>
            </div>
          </>
        )}
        <div>
          <label>Email</label>
          <input type="email" value={email} onChange={(e) => setEmail(e.target.value)} required />
        </div>
        <div>
          <label>Password</label>
          <input type="password" value={password} onChange={(e) => setPassword(e.target.value)} required />
        </div>
        <button className="btn" type="submit" disabled={loading}>
          {loading ? 'Processing...' : mode === 'login' ? 'Sign In' : 'Register'}
        </button>
      </form>
      <div style={{ marginTop: 14, textAlign: 'center' }}>
        <button
          className="btn btn-secondary"
          type="button"
          onClick={() => setMode(mode === 'login' ? 'register' : 'login')}
        >
          {mode === 'login' ? 'Need an account? Register' : 'Already registered? Sign In'}
        </button>
      </div>
    </div>
  );
};
