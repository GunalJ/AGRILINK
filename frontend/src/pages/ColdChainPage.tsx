import React, { useEffect, useState } from 'react';
import { LineChart, Line, XAxis, YAxis, Tooltip, ResponsiveContainer } from 'recharts';
import { api } from '../services/api';
import { IoTAlert, IoTReading } from '../types';
import { RiskBadge } from '../components/RiskBadge';

export const ColdChainPage: React.FC = () => {
  const [readings, setReadings] = useState<IoTReading[]>([]);
  const [alerts, setAlerts] = useState<IoTAlert[]>([]);
  const [simulating, setSimulating] = useState(false);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');

  const load = async () => {
    setLoading(true);
    setError('');
    try {
      const [r, a] = await Promise.all([api.getIoTReadings(), api.getIoTAlerts()]);
      setReadings(r as IoTReading[]);
      setAlerts(a as IoTAlert[]);
    } catch (err: unknown) {
      setError(err instanceof Error ? err.message : 'Failed to load IoT telemetry');
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    load();
  }, []);

  const triggerSim = async () => {
    setSimulating(true);
    try {
      await api.simulateIoT();
      await load();
    } finally {
      setSimulating(false);
    }
  };

  const resolve = async (id: number) => {
    await api.resolveAlert(id);
    await load();
  };

  return (
    <div>
      <div className="topbar">
        <div>
          <h1 className="page-title">IoT Cold-Chain Monitoring</h1>
          <p className="page-sub">Real-time temperature, humidity, ethylene, vibration & Isolation Forest anomaly alerts</p>
        </div>
        <button className="btn" onClick={triggerSim} disabled={simulating}>
          {simulating ? 'Simulating...' : 'Simulate IoT Telemetry Cycle'}
        </button>
      </div>

      {error && <div className="alert-box alert-error">{error}</div>}
      {loading && <div className="card" style={{ marginBottom: 16 }}>Loading cold-chain telemetry...</div>}

      <div className="grid grid-4" style={{ marginBottom: 16 }}>
        <div className="card">
          <div className="kpi-label">Readings Logged</div>
          <div className="kpi-value">{readings.length}</div>
        </div>
        <div className="card">
          <div className="kpi-label">Anomalies Flagged</div>
          <div className="kpi-value" style={{ color: 'var(--danger)' }}>
            {readings.filter((r) => r.is_anomaly).length}
          </div>
        </div>
        <div className="card">
          <div className="kpi-label">Open Alerts</div>
          <div className="kpi-value">{alerts.filter((a) => !a.resolved).length}</div>
        </div>
        <div className="card">
          <div className="kpi-label">Latest Temp</div>
          <div className="kpi-value">{readings[0] ? `${readings[0].temperature_c}°C` : '—'}</div>
        </div>
      </div>

      <div className="card" style={{ marginBottom: 16 }}>
        <h3 style={{ marginTop: 0 }}>Temperature & Humidity Stream</h3>
        <div style={{ height: 250 }}>
          <ResponsiveContainer width="100%" height="100%">
            <LineChart data={[...readings].reverse().slice(-30)}>
              <XAxis dataKey="batch_code" tick={{ fontSize: 10 }} />
              <YAxis />
              <Tooltip />
              <Line type="monotone" dataKey="temperature_c" stroke="#dc2626" name="Temp °C" />
              <Line type="monotone" dataKey="humidity_pct" stroke="#2563eb" name="Humidity %" />
            </LineChart>
          </ResponsiveContainer>
        </div>
      </div>

      <div className="card" style={{ marginBottom: 16, overflowX: 'auto' }}>
        <h3 style={{ marginTop: 0 }}>Cold-Chain Alerts</h3>
        {alerts.length === 0 ? (
          <p style={{ color: 'var(--muted)' }}>No alerts detected yet. Trigger an IoT simulation cycle to test fault scenarios.</p>
        ) : (
          <table>
            <thead>
              <tr>
                <th>Batch</th>
                <th>Severity</th>
                <th>Message</th>
                <th>Status</th>
                <th>Action</th>
              </tr>
            </thead>
            <tbody>
              {alerts.map((a) => (
                <tr key={a.id}>
                  <td><strong>{a.batch_code}</strong></td>
                  <td><RiskBadge level={a.severity} /></td>
                  <td>{a.message}</td>
                  <td><RiskBadge level={a.resolved ? 'Resolved' : 'Critical'} /></td>
                  <td>
                    {!a.resolved && (
                      <button className="btn btn-secondary" onClick={() => resolve(a.id)}>Resolve</button>
                    )}
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        )}
      </div>

      <div className="card" style={{ overflowX: 'auto' }}>
        <h3 style={{ marginTop: 0 }}>Latest Sensor Telemetry</h3>
        <table>
          <thead>
            <tr>
              <th>Sensor</th>
              <th>Batch</th>
              <th>Mode</th>
              <th>Temp (°C)</th>
              <th>Humidity (%)</th>
              <th>Ethylene</th>
              <th>Vibration</th>
              <th>Status</th>
            </tr>
          </thead>
          <tbody>
            {readings.slice(0, 15).map((r) => (
              <tr key={r.id}>
                <td>{r.sensor_code}</td>
                <td><strong>{r.batch_code}</strong></td>
                <td>{r.condition_mode}</td>
                <td>{r.temperature_c}</td>
                <td>{r.humidity_pct}</td>
                <td>{r.ethylene_ppm} ppm</td>
                <td>{r.vibration_g} g</td>
                <td><RiskBadge level={r.is_anomaly ? 'Anomaly' : 'Normal'} /></td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </div>
  );
};
