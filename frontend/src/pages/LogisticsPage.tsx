import React, { useEffect, useState } from 'react';
import { api } from '../services/api';
import { RiskBadge } from '../components/RiskBadge';

interface LogisticsRec {
  distance_km: number;
  estimated_hours: number;
  logistics_options: {
    provider_id: number;
    company_name: string;
    vehicle_type: string;
    refrigerated: boolean;
    freight_cost_inr: number;
    expected_transit_spoilage_pct: number;
    rating: number;
  }[];
  storage_options: {
    storage_id: number;
    facility_name: string;
    mandi_location: string;
    available_capacity_quintals: number;
    cost_per_quintal_per_day: number;
    estimated_total_cost_inr: number;
    target_temp_c: number;
  }[];
}

export const LogisticsPage: React.FC = () => {
  const [crop, setCrop] = useState('Tomato');
  const [origin, setOrigin] = useState('Nashik APMC');
  const [dest, setDest] = useState('Pune APMC');
  const [qty, setQty] = useState(100);
  const [days, setDays] = useState(4);
  const [rec, setRec] = useState<LogisticsRec | null>(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState('');

  const run = async () => {
    setLoading(true);
    setError('');
    try {
      const data = await api.recommendLogistics({
        crop,
        origin_mandi: origin,
        destination_mandi: dest,
        quantity_quintals: qty,
        storage_days: days,
      });
      setRec(data as LogisticsRec);
    } catch (err: unknown) {
      setError(err instanceof Error ? err.message : 'Failed to load logistics options');
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    run();
  }, []);

  return (
    <div>
      <div className="topbar">
        <div>
          <h1 className="page-title">Logistics & Cold-Storage Selector</h1>
          <p className="page-sub">Compare freight costs, transit spoilage risk, and verified cold-storage capacity</p>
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
            </select>
          </div>
          <div>
            <label>Origin Mandi</label>
            <select value={origin} onChange={(e) => setOrigin(e.target.value)}>
              <option>Nashik APMC</option>
              <option>Lasalgaon APMC</option>
              <option>Pune APMC</option>
              <option>Satara APMC</option>
            </select>
          </div>
          <div>
            <label>Destination Mandi</label>
            <select value={dest} onChange={(e) => setDest(e.target.value)}>
              <option>Pune APMC</option>
              <option>Mumbai Vashi APMC</option>
              <option>Nashik APMC</option>
              <option>Solapur APMC</option>
            </select>
          </div>
          <div>
            <label>Quantity (qtl)</label>
            <input type="number" value={qty} onChange={(e) => setQty(Number(e.target.value))} />
          </div>
          <div>
            <label>Storage Days</label>
            <input type="number" value={days} onChange={(e) => setDays(Number(e.target.value))} />
          </div>
        </div>
        <div style={{ marginTop: 12 }}>
          <button className="btn" onClick={run} disabled={loading}>
            {loading ? 'Comparing...' : 'Compare Routes & Storage'}
          </button>
        </div>
      </div>

      {error && <div className="alert-box alert-error">{error}</div>}

      {rec && (
        <>
          <div className="grid grid-2" style={{ marginBottom: 16 }}>
            <div className="card">
              <div className="kpi-label">Route Distance</div>
              <div className="kpi-value">{rec.distance_km} km</div>
            </div>
            <div className="card">
              <div className="kpi-label">Estimated Transit Time</div>
              <div className="kpi-value">{rec.estimated_hours} hours</div>
            </div>
          </div>

          <div className="card" style={{ marginBottom: 16, overflowX: 'auto' }}>
            <h3 style={{ marginTop: 0 }}>Fleet Options</h3>
            <table>
              <thead>
                <tr>
                  <th>Carrier</th>
                  <th>Vehicle</th>
                  <th>Cold Chain</th>
                  <th>Freight (₹)</th>
                  <th>Est. Transit Spoilage</th>
                  <th>Rating</th>
                </tr>
              </thead>
              <tbody>
                {rec.logistics_options.map((l) => (
                  <tr key={l.provider_id}>
                    <td><strong>{l.company_name}</strong></td>
                    <td>{l.vehicle_type}</td>
                    <td><RiskBadge level={l.refrigerated ? 'Refrigerated' : 'Ambient'} /></td>
                    <td>₹{l.freight_cost_inr.toLocaleString()}</td>
                    <td>{l.expected_transit_spoilage_pct}%</td>
                    <td>⭐ {l.rating}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>

          <div className="card" style={{ overflowX: 'auto' }}>
            <h3 style={{ marginTop: 0 }}>Cold-Storage Facilities</h3>
            <table>
              <thead>
                <tr>
                  <th>Facility</th>
                  <th>Location</th>
                  <th>Available (qtl)</th>
                  <th>Rate (₹/qtl/day)</th>
                  <th>Total Est. ({days}d)</th>
                  <th>Target Temp</th>
                </tr>
              </thead>
              <tbody>
                {rec.storage_options.map((s) => (
                  <tr key={s.storage_id}>
                    <td><strong>{s.facility_name}</strong></td>
                    <td>{s.mandi_location}</td>
                    <td>{s.available_capacity_quintals}</td>
                    <td>₹{s.cost_per_quintal_per_day}</td>
                    <td>₹{s.estimated_total_cost_inr.toLocaleString()}</td>
                    <td>{s.target_temp_c}°C</td>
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
