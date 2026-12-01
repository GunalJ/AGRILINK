import React, { useEffect, useState } from 'react';
import { api } from '../services/api';
import { Farmer, LoanApplicationItem } from '../types';
import { RiskBadge } from '../components/RiskBadge';

export const FinancePage: React.FC = () => {
  const [farmers, setFarmers] = useState<Farmer[]>([]);
  const [apps, setApps] = useState<LoanApplicationItem[]>([]);
  const [farmerId, setFarmerId] = useState(1);
  const [purpose, setPurpose] = useState('cold_storage');
  const [amount, setAmount] = useState(18000);
  const [tenure, setTenure] = useState(30);
  const [feedback, setFeedback] = useState('');
  const [error, setError] = useState('');
  const [loading, setLoading] = useState(true);

  const load = async () => {
    setLoading(true);
    setError('');
    try {
      const [f, a] = await Promise.all([api.getFarmers(), api.getLoanApplications()]);
      setFarmers(f as Farmer[]);
      setApps(a as LoanApplicationItem[]);
    } catch (err: unknown) {
      setError(err instanceof Error ? err.message : 'Failed to load finance data');
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    load();
  }, []);

  const submit = async (e: React.FormEvent) => {
    e.preventDefault();
    const res = (await api.submitLoan({
      farmer_id: farmerId,
      purpose,
      requested_amount: amount,
      tenure_days: tenure,
    })) as { application_code: string; credit_score_value: number; expected_net_benefit: number; approval_recommendation: string };
    setFeedback(
      `Application ${res.application_code} scored: Credit Score ${res.credit_score_value}/900 | Expected Net Benefit ₹${res.expected_net_benefit.toLocaleString()} | ${res.approval_recommendation}`
    );
    await load();
  };

  const act = async (id: number, action: string) => {
    await api.actOnLoan(id, action);
    await load();
  };

  return (
    <div>
      <div className="topbar">
        <div>
          <h1 className="page-title">Agricultural Micro-Finance & Credit Scoring</h1>
          <p className="page-sub">Short-term storage & transport loans backed by ML default-risk scoring and expected net benefit</p>
        </div>
      </div>

      {error && <div className="alert-box alert-error">{error}</div>}
      {loading && <div className="card" style={{ marginBottom: 16 }}>Loading micro-finance records...</div>}
      {feedback && <div className="alert-box alert-success">{feedback}</div>}

      <div className="card" style={{ marginBottom: 16 }}>
        <h3 style={{ marginTop: 0 }}>Apply for Short-Term Micro-Loan</h3>
        <form onSubmit={submit} className="form-grid">
          <div>
            <label>Farmer</label>
            <select value={farmerId} onChange={(e) => setFarmerId(Number(e.target.value))}>
              {farmers.map((f) => (
                <option key={f.id} value={f.id}>{f.name} ({f.district})</option>
              ))}
            </select>
          </div>
          <div>
            <label>Purpose</label>
            <select value={purpose} onChange={(e) => setPurpose(e.target.value)}>
              <option value="cold_storage">Cold Storage</option>
              <option value="transport">Transport</option>
              <option value="packaging">Packaging</option>
              <option value="sorting_grading">Sorting / Grading</option>
              <option value="working_capital">Working Capital</option>
            </select>
          </div>
          <div>
            <label>Requested Amount (₹)</label>
            <input type="number" min={5000} step={500} value={amount} onChange={(e) => setAmount(Number(e.target.value))} />
          </div>
          <div>
            <label>Tenure (Days)</label>
            <select value={tenure} onChange={(e) => setTenure(Number(e.target.value))}>
              <option value={15}>15 days</option>
              <option value={30}>30 days</option>
              <option value={45}>45 days</option>
              <option value={60}>60 days</option>
            </select>
          </div>
          <div style={{ display: 'flex', alignItems: 'flex-end' }}>
            <button className="btn" type="submit">Score & Apply</button>
          </div>
        </form>
      </div>

      <div className="card" style={{ overflowX: 'auto' }}>
        <h3 style={{ marginTop: 0 }}>Loan Applications & Credit Scores</h3>
        <table>
          <thead>
            <tr>
              <th>Code</th>
              <th>Purpose</th>
              <th>Amount (₹)</th>
              <th>Credit Score</th>
              <th>Risk</th>
              <th>Net Benefit (₹)</th>
              <th>Status</th>
              <th>Workflow</th>
            </tr>
          </thead>
          <tbody>
            {apps.map((a) => (
              <tr key={a.id}>
                <td><strong>{a.application_code}</strong></td>
                <td>{a.purpose}</td>
                <td>₹{a.requested_amount.toLocaleString()}</td>
                <td>{a.credit_score ?? '—'}/900</td>
                <td><RiskBadge level={a.risk_category || 'Pending'} /></td>
                <td>₹{a.expected_net_benefit.toLocaleString()}</td>
                <td><RiskBadge level={a.status} /></td>
                <td style={{ display: 'flex', gap: 6 }}>
                  {a.status === 'pending' && (
                    <>
                      <button className="btn" style={{ padding: '5px 10px' }} onClick={() => act(a.id, 'approve')}>Approve</button>
                      <button className="btn btn-secondary" style={{ padding: '5px 10px' }} onClick={() => act(a.id, 'reject')}>Reject</button>
                    </>
                  )}
                  {a.status === 'approved' && (
                    <button className="btn" style={{ padding: '5px 10px' }} onClick={() => act(a.id, 'disburse')}>Disburse</button>
                  )}
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </div>
  );
};
