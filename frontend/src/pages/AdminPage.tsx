import React, { useEffect, useState } from 'react';
import { api } from '../services/api';

export const AdminPage: React.FC = () => {
  const [analytics, setAnalytics] = useState<Record<string, number>>({});
  const [metrics, setMetrics] = useState<Record<string, unknown>>({});
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');

  useEffect(() => {
    Promise.all([api.getAdminAnalytics(), api.getModelMetrics()])
      .then(([a, m]) => {
        setAnalytics(a as Record<string, number>);
        setMetrics(m as Record<string, unknown>);
      })
      .catch((err: unknown) => setError(err instanceof Error ? err.message : 'Failed to load analytics'))
      .finally(() => setLoading(false));
  }, []);

  return (
    <div>
      <div className="topbar">
        <div>
          <h1 className="page-title">Admin & FPO Operations Analytics</h1>
          <p className="page-sub">Platform telemetry, GMV, credit portfolio, and ML validation benchmarks</p>
        </div>
      </div>

      {error && <div className="alert-box alert-error">{error}</div>}
      {loading && <div className="card" style={{ marginBottom: 16 }}>Loading analytics...</div>}

      <div className="grid grid-4" style={{ marginBottom: 16 }}>
        <div className="card"><div className="kpi-label">Farmers</div><div className="kpi-value">{analytics.total_farmers ?? 0}</div></div>
        <div className="card"><div className="kpi-label">Produce Volume</div><div className="kpi-value">{analytics.total_produce_quintals ?? 0} qtl</div></div>
        <div className="card"><div className="kpi-label">Marketplace GMV</div><div className="kpi-value">₹{(analytics.marketplace_gmv_inr ?? 0).toLocaleString()}</div></div>
        <div className="card"><div className="kpi-label">Active Alerts</div><div className="kpi-value">{analytics.active_cold_chain_alerts ?? 0}</div></div>
      </div>

      <div className="card">
        <h3 style={{ marginTop: 0 }}>Model Evaluation Summary</h3>
        <pre style={{ background: '#f8fbf9', padding: 14, borderRadius: 8, overflowX: 'auto', fontSize: '0.8rem' }}>
          {JSON.stringify(metrics, null, 2)}
        </pre>
      </div>
    </div>
  );
};
