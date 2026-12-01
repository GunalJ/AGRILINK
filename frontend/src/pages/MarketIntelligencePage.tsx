import React, { useEffect, useState } from 'react';
import { LineChart, Line, XAxis, YAxis, Tooltip, ResponsiveContainer, BarChart, Bar } from 'recharts';
import { api } from '../services/api';
import { DemandForecastResponse, PriceForecastResponse } from '../types';

export const MarketIntelligencePage: React.FC = () => {
  const [crop, setCrop] = useState('Tomato');
  const [mandi, setMandi] = useState('Nashik APMC');
  const [history, setHistory] = useState<{ date: string; modal_price: number; arrivals_tonnes: number }[]>([]);
  const [forecast, setForecast] = useState<PriceForecastResponse | null>(null);
  const [demand, setDemand] = useState<DemandForecastResponse | null>(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState('');

  const load = async () => {
    setLoading(true);
    setError('');
    try {
      const [h, f, d] = await Promise.all([
        api.getMarketPrices(crop, mandi, 45),
        api.forecastPrice(crop, mandi),
        api.forecastDemand(crop, mandi),
      ]);
      setHistory(h as { date: string; modal_price: number; arrivals_tonnes: number }[]);
      setForecast(f as PriceForecastResponse);
      setDemand(d as DemandForecastResponse);
    } catch (err: unknown) {
      setError(err instanceof Error ? err.message : 'Failed to load market data');
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    load();
  }, [crop, mandi]);

  return (
    <div>
      <div className="topbar">
        <div>
          <h1 className="page-title">Market Intelligence & Price Forecasting</h1>
          <p className="page-sub">Agmarknet/e-NAM price series, 1/3/7-day XGBoost forecasts, and LightGBM supply pressure</p>
        </div>
        <div style={{ display: 'flex', gap: 10 }}>
          <select value={crop} onChange={(e) => setCrop(e.target.value)} style={{ width: 150 }}>
            <option>Tomato</option>
            <option>Onion</option>
            <option>Potato</option>
            <option>Banana</option>
            <option>Grapes</option>
          </select>
          <select value={mandi} onChange={(e) => setMandi(e.target.value)} style={{ width: 200 }}>
            <option>Nashik APMC</option>
            <option>Pune APMC</option>
            <option>Lasalgaon APMC</option>
            <option>Mumbai Vashi APMC</option>
            <option>Satara APMC</option>
          </select>
        </div>
      </div>

      {error && <div className="alert-box alert-error">{error}</div>}
      {loading && <div className="card">Loading market intelligence...</div>}

      {forecast && demand && (
        <>
          <div className="grid grid-4" style={{ marginBottom: 16 }}>
            <div className="card">
              <div className="kpi-label">Current Modal Price</div>
              <div className="kpi-value">₹{forecast.current_modal_price.toLocaleString()}</div>
              <div className="kpi-sub">per quintal</div>
            </div>
            {forecast.forecasts.map((f) => (
              <div className="card" key={f.horizon_days}>
                <div className="kpi-label">{f.horizon_days}-Day Forecast</div>
                <div className="kpi-value">₹{f.predicted_modal_price.toLocaleString()}</div>
                <div className="kpi-sub">
                  {f.expected_change_pct >= 0 ? '+' : ''}{f.expected_change_pct}% (CI ₹{f.lower_ci.toFixed(0)}–₹{f.upper_ci.toFixed(0)})
                </div>
              </div>
            ))}
          </div>

          <div className="grid grid-2" style={{ marginBottom: 16 }}>
            <div className="card">
              <h3 style={{ marginTop: 0 }}>45-Day Modal Price History (₹/qtl)</h3>
              <div style={{ height: 260 }}>
                <ResponsiveContainer width="100%" height="100%">
                  <LineChart data={history}>
                    <XAxis dataKey="date" tick={{ fontSize: 10 }} />
                    <YAxis />
                    <Tooltip />
                    <Line type="monotone" dataKey="modal_price" stroke="#15803d" strokeWidth={2} dot={false} />
                  </LineChart>
                </ResponsiveContainer>
              </div>
            </div>

            <div className="card">
              <h3 style={{ marginTop: 0 }}>SHAP Price Drivers & Supply Balance</h3>
              <div className="alert-box alert-success">
                <strong>Next-Day Arrivals:</strong> {demand.predicted_arrivals_tonnes} T | <strong>Demand:</strong>{' '}
                {demand.predicted_demand_tonnes} T | <strong>Balance:</strong> {demand.demand_supply_balance}
              </div>
              <div style={{ height: 200 }}>
                <ResponsiveContainer width="100%" height="100%">
                  <BarChart data={forecast.top_drivers} layout="vertical">
                    <XAxis type="number" />
                    <YAxis type="category" dataKey="feature" width={150} tick={{ fontSize: 11 }} />
                    <Tooltip />
                    <Bar dataKey="shap_value" fill="#1d4ed8" />
                  </BarChart>
                </ResponsiveContainer>
              </div>
            </div>
          </div>
        </>
      )}
    </div>
  );
};
