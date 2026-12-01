const API_BASE = import.meta.env.VITE_API_BASE_URL || 'http://localhost:8000/api/v1';

async function request<T>(path: string, options: RequestInit = {}): Promise<T> {
  const token = localStorage.getItem('agrilink_token');
  const headers: Record<string, string> = {
    'Content-Type': 'application/json',
    ...(options.headers as Record<string, string>),
  };
  if (token) {
    headers['Authorization'] = `Bearer ${token}`;
  }

  const res = await fetch(`${API_BASE}${path}`, { ...options, headers });
  if (!res.ok) {
    const errBody = await res.json().catch(() => ({}));
    throw new Error(errBody.detail || `Request failed (${res.status})`);
  }
  return res.json() as Promise<T>;
}

export const api = {
  API_BASE,
  login: (email: string, password: string) =>
    request('/auth/login', { method: 'POST', body: JSON.stringify({ email, password }) }),
  register: (payload: Record<string, unknown>) =>
    request('/auth/register', { method: 'POST', body: JSON.stringify(payload) }),
  getFarmers: () => request('/farmers'),
  getBatches: () => request('/produce/batches'),
  createBatch: (payload: Record<string, unknown>) =>
    request('/produce/batches', { method: 'POST', body: JSON.stringify(payload) }),
  evaluateDecision: (payload: Record<string, unknown>) =>
    request('/produce/recommend', { method: 'POST', body: JSON.stringify(payload) }),
  getMarketPrices: (crop: string, mandi: string, days = 45) =>
    request(`/market/prices?crop=${encodeURIComponent(crop)}&mandi=${encodeURIComponent(mandi)}&days=${days}`),
  forecastPrice: (crop: string, mandi: string) =>
    request('/market/forecast/price', { method: 'POST', body: JSON.stringify({ crop, mandi, horizons: [1, 3, 7] }) }),
  forecastDemand: (crop: string, mandi: string) =>
    request(`/market/forecast/demand?crop=${encodeURIComponent(crop)}&mandi=${encodeURIComponent(mandi)}`),
  getIoTReadings: (batchCode?: string) =>
    request(`/iot/readings${batchCode ? `?batch_code=${encodeURIComponent(batchCode)}` : ''}`),
  getIoTAlerts: () => request('/iot/alerts'),
  resolveAlert: (id: number) => request(`/iot/alerts/${id}/resolve`, { method: 'POST' }),
  simulateIoT: () => request('/iot/simulate?cycles=1', { method: 'POST' }),
  getListings: () => request('/marketplace/listings?status_filter='),
  createListing: (payload: Record<string, unknown>) =>
    request('/marketplace/listings', { method: 'POST', body: JSON.stringify(payload) }),
  getBuyerMatches: (listingId: number) => request(`/marketplace/listings/${listingId}/matches`),
  getBuyers: () => request('/marketplace/buyers'),
  getOrders: () => request('/marketplace/orders'),
  placeOrder: (payload: Record<string, unknown>) =>
    request('/marketplace/orders', { method: 'POST', body: JSON.stringify(payload) }),
  recommendLogistics: (payload: Record<string, unknown>) =>
    request('/logistics/recommend', { method: 'POST', body: JSON.stringify(payload) }),
  getLoanApplications: () => request('/finance/applications'),
  submitLoan: (payload: Record<string, unknown>) =>
    request('/finance/applications', { method: 'POST', body: JSON.stringify(payload) }),
  actOnLoan: (id: number, action: string) =>
    request(`/finance/applications/${id}/action`, { method: 'POST', body: JSON.stringify({ action }) }),
  getActiveLoans: () => request('/finance/loans'),
  getTraceability: (batchCode: string) => request(`/traceability/${encodeURIComponent(batchCode)}`),
  logTraceEvent: (payload: Record<string, unknown>) =>
    request('/traceability/events', { method: 'POST', body: JSON.stringify(payload) }),
  getAdminAnalytics: () => request('/admin/analytics'),
  getModelMetrics: () => request('/admin/model-metrics'),
};
