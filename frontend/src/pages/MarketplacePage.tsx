import React, { useEffect, useState } from 'react';
import { api } from '../services/api';
import { BuyerMatch, MarketplaceListing } from '../types';
import { RiskBadge } from '../components/RiskBadge';

export const MarketplacePage: React.FC = () => {
  const [listings, setListings] = useState<MarketplaceListing[]>([]);
  const [buyers, setBuyers] = useState<{ id: number; company_name: string; buyer_type: string; max_price_per_quintal: number }[]>([]);
  const [orders, setOrders] = useState<{ id: number; order_code: string; quantity_quintals: number; gross_amount: number; net_farmer_payout: number; status: string }[]>([]);
  const [selectedListing, setSelectedListing] = useState<number | null>(null);
  const [matches, setMatches] = useState<BuyerMatch[]>([]);
  const [orderQty, setOrderQty] = useState(20);
  const [buyerId, setBuyerId] = useState(1);
  const [msg, setMsg] = useState('');
  const [error, setError] = useState('');
  const [loading, setLoading] = useState(true);

  const load = async () => {
    setLoading(true);
    setError('');
    try {
      const [l, b, o] = await Promise.all([api.getListings(), api.getBuyers(), api.getOrders()]);
      const lArr = l as MarketplaceListing[];
      setListings(lArr);
      setBuyers(b as typeof buyers);
      setOrders(o as typeof orders);
      if (lArr.length > 0 && !selectedListing) {
        setSelectedListing(lArr[0].id);
        const m = (await api.getBuyerMatches(lArr[0].id)) as { matches: BuyerMatch[] };
        setMatches(m.matches);
      }
    } catch (err: unknown) {
      setError(err instanceof Error ? err.message : 'Failed to load marketplace data');
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    load();
  }, []);

  const inspectMatches = async (id: number) => {
    setSelectedListing(id);
    const m = (await api.getBuyerMatches(id)) as { matches: BuyerMatch[] };
    setMatches(m.matches);
  };

  const submitOrder = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!selectedListing) return;
    setMsg('');
    const ord = (await api.placeOrder({
      listing_id: selectedListing,
      buyer_id: buyerId,
      quantity_quintals: orderQty,
    })) as { order_code: string; net_farmer_payout: number };
    setMsg(`Order ${ord.order_code} placed! Net farmer payout: ₹${ord.net_farmer_payout.toLocaleString()}`);
    await load();
  };

  return (
    <div>
      <div className="topbar">
        <div>
          <h1 className="page-title">Digital Farmer-to-Buyer Marketplace</h1>
          <p className="page-sub">Direct listings, multi-criteria AI buyer matching, and transparent escrow settlements</p>
        </div>
      </div>

      {error && <div className="alert-box alert-error">{error}</div>}
      {loading && <div className="card" style={{ marginBottom: 16 }}>Loading marketplace listings...</div>}
      {msg && <div className="alert-box alert-success">{msg}</div>}

      <div className="card" style={{ marginBottom: 16, overflowX: 'auto' }}>
        <h3 style={{ marginTop: 0 }}>Active Produce Listings</h3>
        <table>
          <thead>
            <tr>
              <th>ID</th>
              <th>Crop</th>
              <th>Variety</th>
              <th>Grade</th>
              <th>Available (qtl)</th>
              <th>Asking (₹/qtl)</th>
              <th>Location</th>
              <th>Status</th>
              <th>Matches</th>
            </tr>
          </thead>
          <tbody>
            {listings.map((l) => (
              <tr key={l.id}>
                <td>#{l.id}</td>
                <td><strong>{l.crop}</strong></td>
                <td>{l.variety}</td>
                <td>{l.quality_grade}</td>
                <td>{l.available_quintals}</td>
                <td>₹{l.asking_price_per_quintal}</td>
                <td>{l.location}</td>
                <td><RiskBadge level={l.status} /></td>
                <td>
                  <button className="btn btn-secondary" onClick={() => inspectMatches(l.id)}>Match Buyers</button>
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>

      <div className="grid grid-2" style={{ marginBottom: 16 }}>
        <div className="card" style={{ overflowX: 'auto' }}>
          <h3 style={{ marginTop: 0 }}>Top Matched Buyers {selectedListing ? `(Listing #${selectedListing})` : ''}</h3>
          <table>
            <thead>
              <tr>
                <th>Buyer</th>
                <th>Type</th>
                <th>Max ₹/qtl</th>
                <th>Dist</th>
                <th>Match %</th>
              </tr>
            </thead>
            <tbody>
              {matches.map((m) => (
                <tr key={m.buyer_id}>
                  <td><strong>{m.company_name}</strong></td>
                  <td>{m.buyer_type}</td>
                  <td>₹{m.max_price_per_quintal}</td>
                  <td>{m.distance_km} km</td>
                  <td><RiskBadge level={`${m.match_score}%`} /></td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>

        <div className="card">
          <h3 style={{ marginTop: 0 }}>Place Direct Order</h3>
          <form onSubmit={submitOrder} className="grid">
            <div>
              <label>Buyer</label>
              <select value={buyerId} onChange={(e) => setBuyerId(Number(e.target.value))}>
                {buyers.map((b) => (
                  <option key={b.id} value={b.id}>{b.company_name} ({b.buyer_type})</option>
                ))}
              </select>
            </div>
            <div>
              <label>Quantity (Quintals)</label>
              <input type="number" min={1} value={orderQty} onChange={(e) => setOrderQty(Number(e.target.value))} />
            </div>
            <button className="btn" type="submit" disabled={!selectedListing}>Confirm Direct Order</button>
          </form>
        </div>
      </div>

      <div className="card" style={{ overflowX: 'auto' }}>
        <h3 style={{ marginTop: 0 }}>Marketplace Orders</h3>
        <table>
          <thead>
            <tr>
              <th>Order Code</th>
              <th>Qty (qtl)</th>
              <th>Gross (₹)</th>
              <th>Net Farmer Payout (₹)</th>
              <th>Status</th>
            </tr>
          </thead>
          <tbody>
            {orders.map((o) => (
              <tr key={o.id}>
                <td><strong>{o.order_code}</strong></td>
                <td>{o.quantity_quintals}</td>
                <td>₹{o.gross_amount.toLocaleString()}</td>
                <td>₹{o.net_farmer_payout.toLocaleString()}</td>
                <td><RiskBadge level={o.status} /></td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </div>
  );
};
