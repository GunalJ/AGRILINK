import React, { useEffect, useState } from 'react';
import { api } from '../services/api';
import { Farmer, ProduceBatch } from '../types';
import { RiskBadge } from '../components/RiskBadge';

export const BatchCreatePage: React.FC = () => {
  const [farmers, setFarmers] = useState<Farmer[]>([]);
  const [batches, setBatches] = useState<ProduceBatch[]>([]);
  const [farmerId, setFarmerId] = useState(1);
  const [crop, setCrop] = useState('Tomato');
  const [variety, setVariety] = useState('Abhinav Hybrid');
  const [qty, setQty] = useState(85);
  const [grade, setGrade] = useState('A');
  const [mandi, setMandi] = useState('Nashik APMC');
  const [storageType, setStorageType] = useState('cold_storage');
  const [msg, setMsg] = useState('');
  const [error, setError] = useState('');

  const load = async () => {
    try {
      const [fList, bList] = await Promise.all([api.getFarmers(), api.getBatches()]);
      setFarmers(fList as Farmer[]);
      setBatches(bList as ProduceBatch[]);
    } catch {
      // handled gracefully
    }
  };

  useEffect(() => {
    load();
  }, []);

  const submit = async (e: React.FormEvent) => {
    e.preventDefault();
    setMsg('');
    setError('');
    try {
      const created = (await api.createBatch({
        farmer_id: farmerId,
        crop,
        variety,
        quantity_quintals: qty,
        quality_grade: grade,
        harvest_date: new Date().toISOString().slice(0, 10),
        current_location: mandi.split(' ')[0],
        nearest_mandi: mandi,
        storage_type: storageType,
        packaging_type: 'ventilated_crates',
      })) as ProduceBatch;
      setMsg(`Created batch ${created.batch_code} and anchored HARVEST event on traceability ledger.`);
      load();
    } catch (err: unknown) {
      setError(err instanceof Error ? err.message : 'Batch creation failed');
    }
  };

  return (
    <div>
      <div className="topbar">
        <div>
          <h1 className="page-title">Register Produce Batch</h1>
          <p className="page-sub">Create a harvest batch with automatic QR code and blockchain genesis record</p>
        </div>
      </div>

      {msg && <div className="alert-box alert-success">{msg}</div>}
      {error && <div className="alert-box alert-error">{error}</div>}

      <div className="card" style={{ marginBottom: 20 }}>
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
            <label>Variety</label>
            <input value={variety} onChange={(e) => setVariety(e.target.value)} />
          </div>
          <div>
            <label>Quantity (Quintals)</label>
            <input type="number" value={qty} min={1} onChange={(e) => setQty(Number(e.target.value))} />
          </div>
          <div>
            <label>Grade</label>
            <select value={grade} onChange={(e) => setGrade(e.target.value)}>
              <option value="A">A</option>
              <option value="B">B</option>
              <option value="C">C</option>
            </select>
          </div>
          <div>
            <label>Nearest Mandi</label>
            <select value={mandi} onChange={(e) => setMandi(e.target.value)}>
              <option>Nashik APMC</option>
              <option>Pune APMC</option>
              <option>Lasalgaon APMC</option>
              <option>Satara APMC</option>
            </select>
          </div>
          <div>
            <label>Storage Type</label>
            <select value={storageType} onChange={(e) => setStorageType(e.target.value)}>
              <option value="cold_storage">Cold Storage</option>
              <option value="ambient">Ambient Storage</option>
            </select>
          </div>
          <div style={{ display: 'flex', alignItems: 'flex-end' }}>
            <button className="btn" type="submit">Register Batch & Generate QR</button>
          </div>
        </form>
      </div>

      <div className="card" style={{ overflowX: 'auto' }}>
        <h3 style={{ marginTop: 0 }}>Registered Produce Batches</h3>
        <table>
          <thead>
            <tr>
              <th>Batch Code</th>
              <th>Crop</th>
              <th>Variety</th>
              <th>Qty (qtl)</th>
              <th>Grade</th>
              <th>Location</th>
              <th>Status</th>
            </tr>
          </thead>
          <tbody>
            {batches.map((b) => (
              <tr key={b.id}>
                <td><strong>{b.batch_code}</strong></td>
                <td>{b.crop}</td>
                <td>{b.variety}</td>
                <td>{b.quantity_quintals}</td>
                <td>{b.quality_grade}</td>
                <td>{b.nearest_mandi}</td>
                <td><RiskBadge level={b.status} /></td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </div>
  );
};
