import React, { useEffect, useState } from 'react';
import { BarChart, Bar, XAxis, YAxis, Tooltip, ResponsiveContainer } from 'recharts';
import { api } from '../services/api';
import { DecisionResult } from '../types';
import { RiskBadge } from '../components/RiskBadge';

export const FarmerDashboard: React.FC = () => {
  const [crop, setCrop] = useState('Tomato');
  const [quantity, setQuantity] = useState(100);
  const [grade, setGrade] = useState('A');
  const [mandi, setMandi] = useState('Nashik APMC');
  const [hasStorage, setHasStorage] = useState(true);
  const [tempC, setTempC] = useState(12);
  const [result, setResult] = useState<DecisionResult | null>(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState('');

  const runDecision = async () => {
    setLoading(true);
    setError('');
    try {
      const data = (await api.evaluateDecision({
        batch_code: 'BATCH_10293',
        crop,
        quantity_quintals: quantity,
        quality_grade: grade,
        current_location: mandi.split(' ')[0],
        nearest_mandi: mandi,
        has_storage_access: hasStorage,
        current_temp_c: tempC,
        current_humidity_pct: 88,
        farmer_id: 1,
      })) as DecisionResult;
      setResult(data);
    } catch (err: unknown) {
      setError(err instanceof Error ? err.message : 'Failed to compute recommendation');
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    runDecision();
  }, []);

  return (
    <div>
      <div className="topbar">
        <div>
          <h1 className="page-title">Farmer Decision Engine</h1>
          <p className="page-sub">Compare Sell Today, Cold Storage (2–10d), Split Sell, Transport, and Direct Buyer Realization</p>
        </div>
      </div>

      <div className="card" style={{ marginBottom: 16 }}>
        <div className="form-grid">
          <div>
            <label>Crop</label>
            <select value={crop} onChange={(e) => setCrop(e.target.value)}>
              <option>Tomato</option>
              <option>Onion</option>
              <option>Potato</option>
              <option>Banana</option>
              <option>Grapes</option>
            </select>
          </div>
          <div>
            <label>Quantity (Quintals)</label>
            <input type="number" value={quantity} min={5} onChange={(e) => setQuantity(Number(e.target.value))} />
          </div>
          <div>
            <label>Quality Grade</label>
            <select value={grade} onChange={(e) => setGrade(e.target.value)}>
              <option value="A">Grade A</option>
              <option value="B">Grade B</option>
              <option value="C">Grade C</option>
            </select>
          </div>
          <div>
            <label>Nearest Mandi</label>
            <select value={mandi} onChange={(e) => setMandi(e.target.value)}>
              <option>Nashik APMC</option>
              <option>Pune APMC</option>
              <option>Lasalgaon APMC</option>
              <option>Mumbai Vashi APMC</option>
              <option>Satara APMC</option>
              <option>Nagpur Kalamna APMC</option>
            </select>
          </div>
          <div>
            <label>Storage Temp (°C)</label>
            <input type="number" value={tempC} onChange={(e) => setTempC(Number(e.target.value))} />
          </div>
          <div>
            <label>Cold Storage Access</label>
            <select value={String(hasStorage)} onChange={(e) => setHasStorage(e.target.value === 'true')}>
              <option value="true">Available</option>
              <option value="false">Unavailable</option>
            </select>
          </div>
        </div>
        <div style={{ marginTop: 14 }}>
          <button className="btn" onClick={runDecision} disabled={loading}>
            {loading ? 'Optimizing...' : 'Compute Best Action'}
          </button>
        </div>
      </div>

      {error && <div className="alert-box alert-error">{error}</div>}

      {result && (
        <>
          <div className="card card-highlight" style={{ marginBottom: 16 }}>
            <div style={{ display: 'flex', justifyContent: 'space-between', flexWrap: 'wrap', gap: 12 }}>
              <div>
                <div className="kpi-label">Recommended Action</div>
                <h2 style={{ margin: '6px 0' }}>{result.recommended_action}</h2>
                <div style={{ color: 'var(--muted)' }}>Target Mandi: <strong>{result.recommended_mandi}</strong></div>
              </div>
              <div style={{ textAlign: 'right' }}>
                <div className="kpi-label">Expected Net Revenue</div>
                <div className="kpi-value" style={{ color: 'var(--primary)' }}>₹{result.expected_net_revenue.toLocaleString()}</div>
                <RiskBadge level={result.expected_spoilage_percent < 10 ? 'Low' : result.expected_spoilage_percent < 20 ? 'Medium' : 'High'} />{' '}
                <span style={{ fontSize: '0.85rem' }}>Spoilage: {result.expected_spoilage_percent}% | Confidence: {(result.confidence_score * 100).toFixed(0)}%</span>
              </div>
            </div>
          </div>

          <div className="grid grid-2" style={{ marginBottom: 16 }}>
            <div className="card">
              <h3 style={{ marginTop: 0 }}>Expected Net Revenue by Strategy (₹)</h3>
              <div style={{ height: 280 }}>
                <ResponsiveContainer width="100%" height="100%">
                  <BarChart data={result.alternatives.slice(0, 7)} layout="vertical" margin={{ left: 20 }}>
                    <XAxis type="number" />
                    <YAxis type="category" dataKey="option_name" width={180} tick={{ fontSize: 11 }} />
                    <Tooltip />
                    <Bar dataKey="expected_net_revenue" fill="#15803d" radius={[0, 4, 4, 0]} />
                  </BarChart>
                </ResponsiveContainer>
              </div>
            </div>

            <div className="card">
              <h3 style={{ marginTop: 0 }}>Key Drivers & Financing Fit</h3>
              <ul>
                {result.top_reasons.map((r, i) => (
                  <li key={i} style={{ marginBottom: 8 }}>{r}</li>
                ))}
              </ul>
              {result.credit_recommendation.eligible && (
                <div className="alert-box alert-success">
                  <strong>Micro-Finance Recommended:</strong> ₹{result.credit_recommendation.recommended_amount.toLocaleString()} for{' '}
                  {result.credit_recommendation.purpose} (Net Benefit +₹{result.credit_recommendation.net_expected_benefit.toLocaleString()})
                </div>
              )}
              {result.risk_warnings.map((w, i) => (
                <div key={i} className="alert-box alert-warn">{w}</div>
              ))}
            </div>
          </div>

          <div className="card" style={{ overflowX: 'auto' }}>
            <h3 style={{ marginTop: 0 }}>Full Cost & Realization Comparison</h3>
            <table>
              <thead>
                <tr>
                  <th>Action</th>
                  <th>Mandi</th>
                  <th>Sellable (qtl)</th>
                  <th>Price (₹/qtl)</th>
                  <th>Storage (₹)</th>
                  <th>Transport (₹)</th>
                  <th>Spoilage %</th>
                  <th>Expected Net (₹)</th>
                </tr>
              </thead>
              <tbody>
                {result.alternatives.map((a, idx) => (
                  <tr key={idx}>
                    <td><strong>{a.option_name}</strong></td>
                    <td>{a.mandi}</td>
                    <td>{a.sellable_quantity_quintals}</td>
                    <td>₹{a.expected_sale_price.toLocaleString()}</td>
                    <td>₹{a.storage_cost.toLocaleString()}</td>
                    <td>₹{a.transport_cost.toLocaleString()}</td>
                    <td>{a.expected_spoilage_percent}%</td>
                    <td><strong>₹{a.expected_net_revenue.toLocaleString()}</strong></td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </>
      )}
    </div>
  );
};
