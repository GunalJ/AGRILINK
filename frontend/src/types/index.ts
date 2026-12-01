export interface UserToken {
  access_token: string;
  token_type: string;
  user_id: number;
  email: string;
  full_name: string;
  role: string;
}

export interface Farmer {
  id: number;
  farmer_code: string;
  name: string;
  district: string;
  state: string;
  nearest_mandi: string;
  land_acres: number;
  primary_crop: string;
  has_cold_storage_access: boolean;
  insured: boolean;
  historical_repayment_rate: number;
}

export interface ProduceBatch {
  id: number;
  batch_code: string;
  farmer_id: number;
  crop: string;
  variety: string;
  quantity_quintals: number;
  quality_grade: string;
  harvest_date: string;
  current_location: string;
  nearest_mandi: string;
  storage_type: string;
  packaging_type: string;
  status: string;
  qr_code_path?: string;
}

export interface DecisionOption {
  option_name: string;
  mandi: string;
  storage_days: number;
  sell_now_pct: number;
  expected_sale_price: number;
  sellable_quantity_quintals: number;
  gross_revenue: number;
  storage_cost: number;
  transport_cost: number;
  spoilage_cost: number;
  financing_cost: number;
  marketplace_fee: number;
  expected_net_revenue: number;
  expected_spoilage_percent: number;
}

export interface DecisionResult {
  batch_id: string;
  crop: string;
  quantity_quintals: number;
  current_location: string;
  recommended_action: string;
  recommended_mandi: string;
  expected_net_revenue: number;
  expected_spoilage_percent: number;
  confidence_score: number;
  credit_recommendation: {
    eligible: boolean;
    recommended_amount: number;
    purpose: string;
    net_expected_benefit: number;
    credit_score?: number;
  };
  top_reasons: string[];
  risk_warnings: string[];
  alternatives: DecisionOption[];
}

export interface HorizonForecast {
  horizon_days: number;
  target_date: string;
  predicted_modal_price: number;
  lower_ci: number;
  upper_ci: number;
  expected_change_pct: number;
}

export interface PriceForecastResponse {
  crop: string;
  mandi: string;
  current_modal_price: number;
  forecasts: HorizonForecast[];
  top_drivers: { feature: string; shap_value: number; direction: string }[];
  model_version: string;
}

export interface DemandForecastResponse {
  crop: string;
  mandi: string;
  forecast_date: string;
  predicted_arrivals_tonnes: number;
  predicted_demand_tonnes: number;
  supply_pressure_score: number;
  demand_supply_balance: string;
}

export interface IoTReading {
  id: number;
  sensor_code: string;
  batch_code: string;
  recorded_at: string;
  temperature_c: number;
  humidity_pct: number;
  ethylene_ppm: number;
  vibration_g: number;
  latitude: number;
  longitude: number;
  door_open: boolean;
  battery_pct: number;
  condition_mode: string;
  is_anomaly: boolean;
  anomaly_score: number;
}

export interface IoTAlert {
  id: number;
  batch_code: string;
  alert_type: string;
  severity: string;
  message: string;
  resolved: boolean;
  created_at: string;
}

export interface MarketplaceListing {
  id: number;
  batch_id: number;
  farmer_id: number;
  crop: string;
  variety: string;
  quality_grade: string;
  available_quintals: number;
  asking_price_per_quintal: number;
  location: string;
  delivery_window_days: number;
  status: string;
}

export interface BuyerMatch {
  buyer_id: number;
  company_name: string;
  buyer_type: string;
  district: string;
  distance_km: number;
  max_price_per_quintal: number;
  demand_quintals: number;
  reliability_score: number;
  match_score: number;
  price_compatible: boolean;
}

export interface LoanApplicationItem {
  id: number;
  application_code: string;
  farmer_id: number;
  purpose: string;
  requested_amount: number;
  tenure_days: number;
  expected_net_benefit: number;
  status: string;
  credit_score?: number;
  default_probability?: number;
  risk_category?: string;
  recommended_limit?: number;
  approval_recommendation?: string;
}

export interface TraceabilityTimeline {
  batch_code: string;
  crop: string;
  variety: string;
  quality_grade: string;
  quantity_quintals: number;
  harvest_date: string;
  current_location: string;
  status: string;
  qr_code_path: string;
  timeline: {
    id: number;
    event_type: string;
    actor_name: string;
    actor_role: string;
    location: string;
    event_timestamp: string;
    payload_hash: string;
    tx_hash: string;
    network: string;
    block_number: number;
    verified: boolean;
  }[];
}
