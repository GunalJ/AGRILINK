import React, { useEffect, useState } from 'react';
import { api } from '../services/api';
import { ProduceBatch, TraceabilityTimeline } from '../types';
import { RiskBadge } from '../components/RiskBadge';

export const TraceabilityPage: React.FC = () => {
  const [batches, setBatches] = useState<ProduceBatch[]>([]);
  const [batchCode, setBatchCode] = useState('BATCH_10293');
  const [trace, setTrace] = useState<TraceabilityTimeline | null>(null);
  const [eventType, setEventType] = useState('STORAGE_ENTRY');
  const [actor, setActor] = useState('Nashik AgroCool Hub');
  const [location, setLocation] = useState('Nashik Cold Storage');
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');

  const loadTrace = async (code: string) => {
    setLoading(true);
    setError('');
    try {
      const data = await api.getTraceability(code);
      setTrace(data as TraceabilityTimeline);
    } catch (err: unknown) {
      setError(err instanceof Error ? err.message : 'Failed to load traceability timeline');
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    api.getBatches().then((b) => setBatches(b as ProduceBatch[])).catch(() => {});
    loadTrace(batchCode);
  }, []);

  const addEvent = async (e: React.FormEvent) => {
    e.preventDefault();
    await api.logTraceEvent({
      batch_code: batchCode,
      event_type: eventType,
      actor_name: actor,
      actor_role: 'operator',
      location,
    });
    await loadTrace(batchCode);
  };

  return (
    <div>
      <div className="topbar">
        <div>
          <h1 className="page-title">Blockchain Traceability & QR Scan</h1>
          <p className="page-sub">Tamper-resistant provenance ledger from farm harvest to buyer delivery</p>
        </div>
        <select
          value={batchCode}
          onChange={(e) => {
            setBatchCode(e.target.value);
            loadTrace(e.target.value);
          }}
          style={{ width: 220 }}
        >
          {batches.map((b) => (
            <option key={b.batch_code} value={b.batch_code}>{b.batch_code} — {b.crop}</option>
          ))}
        </select>
      </div>

      {error && <div className="alert-box alert-error">{error}</div>}
      {loading && <div className="card" style={{ marginBottom: 16 }}>Loading blockchain provenance...</div>}

      {trace && (
        <div className="grid grid-2" style={{ marginBottom: 16 }}>
          <div className="card">
            <h3 style={{ marginTop: 0 }}>{trace.batch_code} — {trace.crop} ({trace.variety})</h3>
            <p>Grade <strong>{trace.quality_grade}</strong> • {trace.quantity_quintals} qtl • Harvested {trace.harvest_date}</p>
            <div style={{ marginTop: 14 }}>
              {trace.timeline.map((ev) => (
                <div key={ev.id} style={{ borderLeft: '3px solid var(--primary)', paddingLeft: 12, marginBottom: 14 }}>
                  <div style={{ display: 'flex', justifyContent: 'space-between' }}>
                    <strong>{ev.event_type}</strong>
                    <RiskBadge level={ev.verified ? 'Verified' : 'Pending'} />
                  </div>
                  <div style={{ fontSize: '0.85rem', color: 'var(--muted)' }}>
                    {ev.actor_name} • {ev.location}
                  </div>
                  <div style={{ fontSize: '0.74rem', fontFamily: 'monospace', color: '#334155', wordBreak: 'break-all' }}>
                    Tx: {ev.tx_hash} (Block #{ev.block_number} on {ev.network})
                  </div>
                </div>
              ))}
            </div>
          </div>

          <div className="card" style={{ textAlign: 'center' }}>
            <h3 style={{ marginTop: 0 }}>Consumer QR Verification</h3>
            <img
              src={`${api.API_BASE}/traceability/${trace.batch_code}/qr`}
              alt={`QR code for ${trace.batch_code}`}
              style={{ width: 200, height: 200, border: '1px solid var(--border)', borderRadius: 8 }}
            />
            <p style={{ fontSize: '0.82rem', color: 'var(--muted)' }}>Scan to inspect immutable supply-chain provenance</p>

            <form onSubmit={addEvent} className="grid" style={{ textAlign: 'left', marginTop: 18 }}>
              <label>Anchor New Event</label>
              <select value={eventType} onChange={(e) => setEventType(e.target.value)}>
                <option value="QUALITY_INSPECTION">QUALITY_INSPECTION</option>
                <option value="STORAGE_ENTRY">STORAGE_ENTRY</option>
                <option value="STORAGE_EXIT">STORAGE_EXIT</option>
                <option value="TRANSPORT_START">TRANSPORT_START</option>
                <option value="TRANSPORT_END">TRANSPORT_END</option>
                <option value="BUYER_PURCHASE">BUYER_PURCHASE</option>
                <option value="DELIVERY_CONFIRMATION">DELIVERY_CONFIRMATION</option>
              </select>
              <input value={actor} onChange={(e) => setActor(e.target.value)} placeholder="Actor name" />
              <input value={location} onChange={(e) => setLocation(e.target.value)} placeholder="Location" />
              <button className="btn" type="submit">Anchor on Blockchain</button>
            </form>
          </div>
        </div>
      )}
    </div>
  );
};
