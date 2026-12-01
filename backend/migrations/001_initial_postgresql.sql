-- AgriLink PostgreSQL 16 Full 29-Table Schema Migration

CREATE TABLE market_arrivals (
	id SERIAL NOT NULL, 
	arrival_date DATE NOT NULL, 
	state VARCHAR(100) NOT NULL, 
	district VARCHAR(100) NOT NULL, 
	mandi VARCHAR(120) NOT NULL, 
	crop VARCHAR(64) NOT NULL, 
	arrivals_tonnes FLOAT NOT NULL, 
	buyer_demand_tonnes FLOAT NOT NULL, 
	is_festival BOOLEAN NOT NULL, 
	source VARCHAR(64) NOT NULL, 
	created_at TIMESTAMP WITH TIME ZONE DEFAULT now() NOT NULL, 
	updated_at TIMESTAMP WITH TIME ZONE DEFAULT now() NOT NULL, 
	PRIMARY KEY (id), 
	CONSTRAINT uq_market_arrival_day UNIQUE (arrival_date, mandi, crop)
);

CREATE INDEX ix_market_arrivals_lookup ON market_arrivals (crop, mandi, arrival_date);

CREATE INDEX ix_market_arrivals_arrival_date ON market_arrivals (arrival_date);

CREATE INDEX ix_market_arrivals_crop ON market_arrivals (crop);

CREATE INDEX ix_market_arrivals_mandi ON market_arrivals (mandi);

CREATE TABLE market_prices (
	id SERIAL NOT NULL, 
	price_date DATE NOT NULL, 
	state VARCHAR(100) NOT NULL, 
	district VARCHAR(100) NOT NULL, 
	mandi VARCHAR(120) NOT NULL, 
	crop VARCHAR(64) NOT NULL, 
	variety VARCHAR(80) NOT NULL, 
	min_price FLOAT NOT NULL, 
	max_price FLOAT NOT NULL, 
	modal_price FLOAT NOT NULL, 
	source VARCHAR(64) NOT NULL, 
	created_at TIMESTAMP WITH TIME ZONE DEFAULT now() NOT NULL, 
	updated_at TIMESTAMP WITH TIME ZONE DEFAULT now() NOT NULL, 
	PRIMARY KEY (id), 
	CONSTRAINT uq_market_price_day UNIQUE (price_date, mandi, crop, variety)
);

CREATE INDEX ix_market_prices_mandi ON market_prices (mandi);

CREATE INDEX ix_market_prices_price_date ON market_prices (price_date);

CREATE INDEX ix_market_prices_crop ON market_prices (crop);

CREATE INDEX ix_market_prices_lookup ON market_prices (crop, mandi, price_date);

CREATE INDEX ix_market_prices_district ON market_prices (district);

CREATE TABLE model_versions (
	id SERIAL NOT NULL, 
	model_name VARCHAR(80) NOT NULL, 
	version_tag VARCHAR(48) NOT NULL, 
	algorithm VARCHAR(80) NOT NULL, 
	artifact_path VARCHAR(255) NOT NULL, 
	metrics_json JSONB, 
	is_active BOOLEAN NOT NULL, 
	created_at TIMESTAMP WITH TIME ZONE DEFAULT now() NOT NULL, 
	updated_at TIMESTAMP WITH TIME ZONE DEFAULT now() NOT NULL, 
	PRIMARY KEY (id), 
	CONSTRAINT uq_model_name_version UNIQUE (model_name, version_tag)
);

CREATE INDEX ix_model_versions_model_name ON model_versions (model_name);

CREATE TABLE transport_routes (
	id SERIAL NOT NULL, 
	origin_mandi VARCHAR(120) NOT NULL, 
	destination_mandi VARCHAR(120) NOT NULL, 
	distance_km FLOAT NOT NULL, 
	estimated_hours FLOAT NOT NULL, 
	toll_and_handling_fee FLOAT NOT NULL, 
	road_quality_score FLOAT NOT NULL, 
	created_at TIMESTAMP WITH TIME ZONE DEFAULT now() NOT NULL, 
	updated_at TIMESTAMP WITH TIME ZONE DEFAULT now() NOT NULL, 
	PRIMARY KEY (id)
);

CREATE INDEX ix_transport_routes_destination_mandi ON transport_routes (destination_mandi);

CREATE INDEX ix_transport_routes_origin_mandi ON transport_routes (origin_mandi);

CREATE TABLE users (
	id SERIAL NOT NULL, 
	email VARCHAR(255) NOT NULL, 
	phone VARCHAR(32), 
	full_name VARCHAR(160) NOT NULL, 
	hashed_password VARCHAR(255) NOT NULL, 
	role VARCHAR(32) NOT NULL, 
	is_active BOOLEAN NOT NULL, 
	profile_meta JSONB, 
	created_at TIMESTAMP WITH TIME ZONE DEFAULT now() NOT NULL, 
	updated_at TIMESTAMP WITH TIME ZONE DEFAULT now() NOT NULL, 
	is_deleted BOOLEAN NOT NULL, 
	deleted_at TIMESTAMP WITH TIME ZONE, 
	PRIMARY KEY (id), 
	CONSTRAINT ck_users_role CHECK (role IN ('farmer', 'fpo', 'buyer', 'logistics', 'storage', 'lender', 'admin')), 
	UNIQUE (phone)
);

CREATE INDEX ix_users_is_deleted ON users (is_deleted);

CREATE UNIQUE INDEX ix_users_email ON users (email);

CREATE INDEX ix_users_role ON users (role);

CREATE TABLE weather_data (
	id SERIAL NOT NULL, 
	weather_date DATE NOT NULL, 
	district VARCHAR(100) NOT NULL, 
	latitude FLOAT NOT NULL, 
	longitude FLOAT NOT NULL, 
	temp_max_c FLOAT NOT NULL, 
	temp_min_c FLOAT NOT NULL, 
	temp_mean_c FLOAT NOT NULL, 
	humidity_pct FLOAT NOT NULL, 
	rainfall_mm FLOAT NOT NULL, 
	is_forecast BOOLEAN NOT NULL, 
	source VARCHAR(64) NOT NULL, 
	created_at TIMESTAMP WITH TIME ZONE DEFAULT now() NOT NULL, 
	updated_at TIMESTAMP WITH TIME ZONE DEFAULT now() NOT NULL, 
	PRIMARY KEY (id), 
	CONSTRAINT uq_weather_day_district UNIQUE (weather_date, district)
);

CREATE INDEX ix_weather_data_weather_date ON weather_data (weather_date);

CREATE INDEX ix_weather_data_district ON weather_data (district);

CREATE TABLE audit_logs (
	id SERIAL NOT NULL, 
	user_id INTEGER, 
	action VARCHAR(80) NOT NULL, 
	resource_type VARCHAR(64) NOT NULL, 
	resource_id VARCHAR(64) NOT NULL, 
	details JSONB, 
	created_at TIMESTAMP WITH TIME ZONE DEFAULT now() NOT NULL, 
	updated_at TIMESTAMP WITH TIME ZONE DEFAULT now() NOT NULL, 
	PRIMARY KEY (id), 
	FOREIGN KEY(user_id) REFERENCES users (id)
);

CREATE INDEX ix_audit_logs_action ON audit_logs (action);

CREATE INDEX ix_audit_logs_user_id ON audit_logs (user_id);

CREATE TABLE buyers (
	id SERIAL NOT NULL, 
	user_id INTEGER, 
	company_name VARCHAR(200) NOT NULL, 
	buyer_type VARCHAR(64) NOT NULL, 
	district VARCHAR(100) NOT NULL, 
	state VARCHAR(100) NOT NULL, 
	latitude FLOAT NOT NULL, 
	longitude FLOAT NOT NULL, 
	preferred_crops JSONB, 
	min_quality_grade VARCHAR(8) NOT NULL, 
	max_price_per_quintal FLOAT NOT NULL, 
	demand_quintals FLOAT NOT NULL, 
	reliability_score FLOAT NOT NULL, 
	verified BOOLEAN NOT NULL, 
	created_at TIMESTAMP WITH TIME ZONE DEFAULT now() NOT NULL, 
	updated_at TIMESTAMP WITH TIME ZONE DEFAULT now() NOT NULL, 
	is_deleted BOOLEAN NOT NULL, 
	deleted_at TIMESTAMP WITH TIME ZONE, 
	PRIMARY KEY (id), 
	CONSTRAINT ck_buyers_reliability CHECK (reliability_score >= 0 AND reliability_score <= 5), 
	UNIQUE (user_id), 
	FOREIGN KEY(user_id) REFERENCES users (id)
);

CREATE INDEX ix_buyers_district ON buyers (district);

CREATE INDEX ix_buyers_company_name ON buyers (company_name);

CREATE INDEX ix_buyers_is_deleted ON buyers (is_deleted);

CREATE TABLE fpos (
	id SERIAL NOT NULL, 
	name VARCHAR(200) NOT NULL, 
	registration_no VARCHAR(80) NOT NULL, 
	district VARCHAR(100) NOT NULL, 
	state VARCHAR(100) NOT NULL, 
	member_count INTEGER NOT NULL, 
	contact_user_id INTEGER, 
	verified BOOLEAN NOT NULL, 
	created_at TIMESTAMP WITH TIME ZONE DEFAULT now() NOT NULL, 
	updated_at TIMESTAMP WITH TIME ZONE DEFAULT now() NOT NULL, 
	is_deleted BOOLEAN NOT NULL, 
	deleted_at TIMESTAMP WITH TIME ZONE, 
	PRIMARY KEY (id), 
	UNIQUE (registration_no), 
	FOREIGN KEY(contact_user_id) REFERENCES users (id)
);

CREATE INDEX ix_fpos_name ON fpos (name);

CREATE INDEX ix_fpos_district ON fpos (district);

CREATE INDEX ix_fpos_is_deleted ON fpos (is_deleted);

CREATE TABLE logistics_providers (
	id SERIAL NOT NULL, 
	user_id INTEGER, 
	company_name VARCHAR(180) NOT NULL, 
	vehicle_type VARCHAR(64) NOT NULL, 
	refrigerated BOOLEAN NOT NULL, 
	capacity_quintals FLOAT NOT NULL, 
	cost_per_km_per_quintal FLOAT NOT NULL, 
	base_dispatch_fee FLOAT NOT NULL, 
	home_district VARCHAR(100) NOT NULL, 
	rating FLOAT NOT NULL, 
	available BOOLEAN NOT NULL, 
	created_at TIMESTAMP WITH TIME ZONE DEFAULT now() NOT NULL, 
	updated_at TIMESTAMP WITH TIME ZONE DEFAULT now() NOT NULL, 
	is_deleted BOOLEAN NOT NULL, 
	deleted_at TIMESTAMP WITH TIME ZONE, 
	PRIMARY KEY (id), 
	FOREIGN KEY(user_id) REFERENCES users (id)
);

CREATE INDEX ix_logistics_providers_company_name ON logistics_providers (company_name);

CREATE INDEX ix_logistics_providers_is_deleted ON logistics_providers (is_deleted);

CREATE TABLE model_predictions (
	id SERIAL NOT NULL, 
	model_version_id INTEGER, 
	model_name VARCHAR(80) NOT NULL, 
	entity_ref VARCHAR(80) NOT NULL, 
	input_summary JSONB, 
	prediction_output JSONB, 
	created_at TIMESTAMP WITH TIME ZONE DEFAULT now() NOT NULL, 
	updated_at TIMESTAMP WITH TIME ZONE DEFAULT now() NOT NULL, 
	PRIMARY KEY (id), 
	FOREIGN KEY(model_version_id) REFERENCES model_versions (id)
);

CREATE INDEX ix_model_predictions_model_name ON model_predictions (model_name);

CREATE INDEX ix_model_predictions_entity_ref ON model_predictions (entity_ref);

CREATE TABLE storage_providers (
	id SERIAL NOT NULL, 
	user_id INTEGER, 
	facility_name VARCHAR(180) NOT NULL, 
	district VARCHAR(100) NOT NULL, 
	mandi_location VARCHAR(120) NOT NULL, 
	facility_type VARCHAR(64) NOT NULL, 
	total_capacity_quintals FLOAT NOT NULL, 
	available_capacity_quintals FLOAT NOT NULL, 
	cost_per_quintal_per_day FLOAT NOT NULL, 
	target_temp_c FLOAT NOT NULL, 
	target_humidity_pct FLOAT NOT NULL, 
	has_iot_monitoring BOOLEAN NOT NULL, 
	created_at TIMESTAMP WITH TIME ZONE DEFAULT now() NOT NULL, 
	updated_at TIMESTAMP WITH TIME ZONE DEFAULT now() NOT NULL, 
	is_deleted BOOLEAN NOT NULL, 
	deleted_at TIMESTAMP WITH TIME ZONE, 
	PRIMARY KEY (id), 
	FOREIGN KEY(user_id) REFERENCES users (id)
);

CREATE INDEX ix_storage_providers_district ON storage_providers (district);

CREATE INDEX ix_storage_providers_facility_name ON storage_providers (facility_name);

CREATE INDEX ix_storage_providers_is_deleted ON storage_providers (is_deleted);

CREATE TABLE farmers (
	id SERIAL NOT NULL, 
	user_id INTEGER, 
	fpo_id INTEGER, 
	farmer_code VARCHAR(40) NOT NULL, 
	name VARCHAR(160) NOT NULL, 
	district VARCHAR(100) NOT NULL, 
	state VARCHAR(100) NOT NULL, 
	nearest_mandi VARCHAR(120) NOT NULL, 
	latitude FLOAT NOT NULL, 
	longitude FLOAT NOT NULL, 
	land_acres FLOAT NOT NULL, 
	primary_crop VARCHAR(64) NOT NULL, 
	has_cold_storage_access BOOLEAN NOT NULL, 
	insured BOOLEAN NOT NULL, 
	previous_loans_count INTEGER NOT NULL, 
	previous_defaults_count INTEGER NOT NULL, 
	historical_repayment_rate FLOAT NOT NULL, 
	created_at TIMESTAMP WITH TIME ZONE DEFAULT now() NOT NULL, 
	updated_at TIMESTAMP WITH TIME ZONE DEFAULT now() NOT NULL, 
	is_deleted BOOLEAN NOT NULL, 
	deleted_at TIMESTAMP WITH TIME ZONE, 
	PRIMARY KEY (id), 
	CONSTRAINT ck_farmers_land_acres CHECK (land_acres >= 0), 
	CONSTRAINT ck_farmers_repayment CHECK (historical_repayment_rate >= 0 AND historical_repayment_rate <= 1), 
	UNIQUE (user_id), 
	FOREIGN KEY(user_id) REFERENCES users (id), 
	FOREIGN KEY(fpo_id) REFERENCES fpos (id)
);

CREATE INDEX ix_farmers_nearest_mandi ON farmers (nearest_mandi);

CREATE UNIQUE INDEX ix_farmers_farmer_code ON farmers (farmer_code);

CREATE INDEX ix_farmers_fpo_id ON farmers (fpo_id);

CREATE INDEX ix_farmers_district ON farmers (district);

CREATE INDEX ix_farmers_is_deleted ON farmers (is_deleted);

CREATE TABLE produce_batches (
	id SERIAL NOT NULL, 
	batch_code VARCHAR(48) NOT NULL, 
	farmer_id INTEGER NOT NULL, 
	crop VARCHAR(64) NOT NULL, 
	variety VARCHAR(80) NOT NULL, 
	quantity_quintals FLOAT NOT NULL, 
	quality_grade VARCHAR(8) NOT NULL, 
	harvest_date DATE NOT NULL, 
	current_location VARCHAR(120) NOT NULL, 
	nearest_mandi VARCHAR(120) NOT NULL, 
	storage_type VARCHAR(48) NOT NULL, 
	packaging_type VARCHAR(48) NOT NULL, 
	status VARCHAR(32) NOT NULL, 
	qr_code_path VARCHAR(255), 
	metadata_json JSONB, 
	created_at TIMESTAMP WITH TIME ZONE DEFAULT now() NOT NULL, 
	updated_at TIMESTAMP WITH TIME ZONE DEFAULT now() NOT NULL, 
	is_deleted BOOLEAN NOT NULL, 
	deleted_at TIMESTAMP WITH TIME ZONE, 
	PRIMARY KEY (id), 
	CONSTRAINT ck_batch_qty_positive CHECK (quantity_quintals > 0), 
	CONSTRAINT ck_batch_grade CHECK (quality_grade IN ('A', 'B', 'C')), 
	CONSTRAINT ck_batch_status CHECK (status IN ('harvested', 'stored', 'in_transit', 'listed', 'sold', 'spoiled')), 
	FOREIGN KEY(farmer_id) REFERENCES farmers (id)
);

CREATE INDEX ix_produce_batches_crop ON produce_batches (crop);

CREATE INDEX ix_produce_batches_harvest_date ON produce_batches (harvest_date);

CREATE INDEX ix_produce_batches_farmer_id ON produce_batches (farmer_id);

CREATE UNIQUE INDEX ix_produce_batches_batch_code ON produce_batches (batch_code);

CREATE INDEX ix_produce_batches_is_deleted ON produce_batches (is_deleted);

CREATE INDEX ix_produce_batches_status ON produce_batches (status);

CREATE TABLE alerts (
	id SERIAL NOT NULL, 
	batch_id INTEGER, 
	batch_code VARCHAR(48), 
	alert_type VARCHAR(64) NOT NULL, 
	severity VARCHAR(24) NOT NULL, 
	message TEXT NOT NULL, 
	resolved BOOLEAN NOT NULL, 
	resolved_at TIMESTAMP WITH TIME ZONE, 
	context_json JSONB, 
	created_at TIMESTAMP WITH TIME ZONE DEFAULT now() NOT NULL, 
	updated_at TIMESTAMP WITH TIME ZONE DEFAULT now() NOT NULL, 
	PRIMARY KEY (id), 
	FOREIGN KEY(batch_id) REFERENCES produce_batches (id)
);

CREATE INDEX ix_alerts_batch_code ON alerts (batch_code);

CREATE INDEX ix_alerts_batch_id ON alerts (batch_id);

CREATE INDEX ix_alerts_resolved ON alerts (resolved);

CREATE INDEX ix_alerts_alert_type ON alerts (alert_type);

CREATE TABLE iot_sensors (
	id SERIAL NOT NULL, 
	sensor_code VARCHAR(48) NOT NULL, 
	sensor_type VARCHAR(64) NOT NULL, 
	storage_provider_id INTEGER, 
	logistics_provider_id INTEGER, 
	current_batch_id INTEGER, 
	status VARCHAR(32) NOT NULL, 
	battery_pct FLOAT NOT NULL, 
	created_at TIMESTAMP WITH TIME ZONE DEFAULT now() NOT NULL, 
	updated_at TIMESTAMP WITH TIME ZONE DEFAULT now() NOT NULL, 
	PRIMARY KEY (id), 
	FOREIGN KEY(storage_provider_id) REFERENCES storage_providers (id), 
	FOREIGN KEY(logistics_provider_id) REFERENCES logistics_providers (id), 
	FOREIGN KEY(current_batch_id) REFERENCES produce_batches (id)
);

CREATE UNIQUE INDEX ix_iot_sensors_sensor_code ON iot_sensors (sensor_code);

CREATE TABLE loan_applications (
	id SERIAL NOT NULL, 
	application_code VARCHAR(48) NOT NULL, 
	farmer_id INTEGER NOT NULL, 
	batch_id INTEGER, 
	purpose VARCHAR(48) NOT NULL, 
	requested_amount FLOAT NOT NULL, 
	tenure_days INTEGER NOT NULL, 
	interest_rate_annual_pct FLOAT NOT NULL, 
	expected_crop_revenue FLOAT NOT NULL, 
	expected_spoilage_loss FLOAT NOT NULL, 
	expected_net_benefit FLOAT NOT NULL, 
	status VARCHAR(32) NOT NULL, 
	decision_notes TEXT, 
	created_at TIMESTAMP WITH TIME ZONE DEFAULT now() NOT NULL, 
	updated_at TIMESTAMP WITH TIME ZONE DEFAULT now() NOT NULL, 
	is_deleted BOOLEAN NOT NULL, 
	deleted_at TIMESTAMP WITH TIME ZONE, 
	PRIMARY KEY (id), 
	CONSTRAINT ck_loan_app_amount CHECK (requested_amount > 0), 
	CONSTRAINT ck_loan_app_purpose CHECK (purpose IN ('cold_storage', 'transport', 'packaging', 'sorting_grading', 'working_capital')), 
	CONSTRAINT ck_loan_app_status CHECK (status IN ('pending', 'approved', 'rejected', 'disbursed', 'repaid')), 
	FOREIGN KEY(farmer_id) REFERENCES farmers (id), 
	FOREIGN KEY(batch_id) REFERENCES produce_batches (id)
);

CREATE UNIQUE INDEX ix_loan_applications_application_code ON loan_applications (application_code);

CREATE INDEX ix_loan_applications_batch_id ON loan_applications (batch_id);

CREATE INDEX ix_loan_applications_farmer_id ON loan_applications (farmer_id);

CREATE INDEX ix_loan_applications_status ON loan_applications (status);

CREATE INDEX ix_loan_applications_is_deleted ON loan_applications (is_deleted);

CREATE TABLE produce_listings (
	id SERIAL NOT NULL, 
	batch_id INTEGER NOT NULL, 
	farmer_id INTEGER NOT NULL, 
	crop VARCHAR(64) NOT NULL, 
	variety VARCHAR(80) NOT NULL, 
	quality_grade VARCHAR(8) NOT NULL, 
	available_quintals FLOAT NOT NULL, 
	asking_price_per_quintal FLOAT NOT NULL, 
	location VARCHAR(120) NOT NULL, 
	delivery_window_days INTEGER NOT NULL, 
	status VARCHAR(32) NOT NULL, 
	created_at TIMESTAMP WITH TIME ZONE DEFAULT now() NOT NULL, 
	updated_at TIMESTAMP WITH TIME ZONE DEFAULT now() NOT NULL, 
	is_deleted BOOLEAN NOT NULL, 
	deleted_at TIMESTAMP WITH TIME ZONE, 
	PRIMARY KEY (id), 
	CONSTRAINT ck_listing_qty CHECK (available_quintals >= 0), 
	CONSTRAINT ck_listing_status CHECK (status IN ('active', 'partially_filled', 'sold_out', 'cancelled')), 
	FOREIGN KEY(batch_id) REFERENCES produce_batches (id), 
	FOREIGN KEY(farmer_id) REFERENCES farmers (id)
);

CREATE INDEX ix_produce_listings_is_deleted ON produce_listings (is_deleted);

CREATE INDEX ix_produce_listings_farmer_id ON produce_listings (farmer_id);

CREATE INDEX ix_produce_listings_crop ON produce_listings (crop);

CREATE INDEX ix_produce_listings_status ON produce_listings (status);

CREATE INDEX ix_produce_listings_batch_id ON produce_listings (batch_id);

CREATE TABLE recommendations (
	id SERIAL NOT NULL, 
	batch_id INTEGER NOT NULL, 
	batch_code VARCHAR(48) NOT NULL, 
	recommended_action VARCHAR(160) NOT NULL, 
	recommended_mandi VARCHAR(120) NOT NULL, 
	expected_net_revenue FLOAT NOT NULL, 
	expected_spoilage_percent FLOAT NOT NULL, 
	confidence_score FLOAT NOT NULL, 
	options_comparison JSONB, 
	top_reasons JSONB, 
	credit_recommendation JSONB, 
	risk_warnings JSONB, 
	created_at TIMESTAMP WITH TIME ZONE DEFAULT now() NOT NULL, 
	updated_at TIMESTAMP WITH TIME ZONE DEFAULT now() NOT NULL, 
	PRIMARY KEY (id), 
	FOREIGN KEY(batch_id) REFERENCES produce_batches (id)
);

CREATE INDEX ix_recommendations_batch_id ON recommendations (batch_id);

CREATE INDEX ix_recommendations_batch_code ON recommendations (batch_code);

CREATE TABLE storage_events (
	id SERIAL NOT NULL, 
	batch_id INTEGER NOT NULL, 
	storage_provider_id INTEGER NOT NULL, 
	event_type VARCHAR(32) NOT NULL, 
	quantity_quintals FLOAT NOT NULL, 
	planned_days INTEGER NOT NULL, 
	estimated_cost FLOAT NOT NULL, 
	event_time TIMESTAMP WITH TIME ZONE DEFAULT now() NOT NULL, 
	notes TEXT, 
	created_at TIMESTAMP WITH TIME ZONE DEFAULT now() NOT NULL, 
	updated_at TIMESTAMP WITH TIME ZONE DEFAULT now() NOT NULL, 
	PRIMARY KEY (id), 
	FOREIGN KEY(batch_id) REFERENCES produce_batches (id), 
	FOREIGN KEY(storage_provider_id) REFERENCES storage_providers (id)
);

CREATE INDEX ix_storage_events_batch_id ON storage_events (batch_id);

CREATE TABLE traceability_events (
	id SERIAL NOT NULL, 
	batch_id INTEGER NOT NULL, 
	batch_code VARCHAR(48) NOT NULL, 
	event_type VARCHAR(64) NOT NULL, 
	actor_name VARCHAR(160) NOT NULL, 
	actor_role VARCHAR(48) NOT NULL, 
	location VARCHAR(160) NOT NULL, 
	event_timestamp TIMESTAMP WITH TIME ZONE DEFAULT now() NOT NULL, 
	payload_hash VARCHAR(128) NOT NULL, 
	details JSONB, 
	created_at TIMESTAMP WITH TIME ZONE DEFAULT now() NOT NULL, 
	updated_at TIMESTAMP WITH TIME ZONE DEFAULT now() NOT NULL, 
	PRIMARY KEY (id), 
	FOREIGN KEY(batch_id) REFERENCES produce_batches (id)
);

CREATE INDEX ix_traceability_events_batch_code ON traceability_events (batch_code);

CREATE INDEX ix_traceability_events_event_type ON traceability_events (event_type);

CREATE INDEX ix_traceability_events_batch_id ON traceability_events (batch_id);

CREATE TABLE transport_events (
	id SERIAL NOT NULL, 
	batch_id INTEGER NOT NULL, 
	logistics_provider_id INTEGER NOT NULL, 
	route_id INTEGER, 
	origin VARCHAR(120) NOT NULL, 
	destination VARCHAR(120) NOT NULL, 
	status VARCHAR(32) NOT NULL, 
	dispatch_time TIMESTAMP WITH TIME ZONE, 
	arrival_time TIMESTAMP WITH TIME ZONE, 
	freight_cost FLOAT NOT NULL, 
	created_at TIMESTAMP WITH TIME ZONE DEFAULT now() NOT NULL, 
	updated_at TIMESTAMP WITH TIME ZONE DEFAULT now() NOT NULL, 
	PRIMARY KEY (id), 
	FOREIGN KEY(batch_id) REFERENCES produce_batches (id), 
	FOREIGN KEY(logistics_provider_id) REFERENCES logistics_providers (id), 
	FOREIGN KEY(route_id) REFERENCES transport_routes (id)
);

CREATE INDEX ix_transport_events_batch_id ON transport_events (batch_id);

CREATE TABLE blockchain_records (
	id SERIAL NOT NULL, 
	traceability_event_id INTEGER, 
	batch_code VARCHAR(48) NOT NULL, 
	network VARCHAR(64) NOT NULL, 
	contract_address VARCHAR(80) NOT NULL, 
	tx_hash VARCHAR(128) NOT NULL, 
	block_number INTEGER NOT NULL, 
	data_hash VARCHAR(128) NOT NULL, 
	verified BOOLEAN NOT NULL, 
	created_at TIMESTAMP WITH TIME ZONE DEFAULT now() NOT NULL, 
	updated_at TIMESTAMP WITH TIME ZONE DEFAULT now() NOT NULL, 
	PRIMARY KEY (id), 
	FOREIGN KEY(traceability_event_id) REFERENCES traceability_events (id)
);

CREATE INDEX ix_blockchain_records_batch_code ON blockchain_records (batch_code);

CREATE INDEX ix_blockchain_records_traceability_event_id ON blockchain_records (traceability_event_id);

CREATE UNIQUE INDEX ix_blockchain_records_tx_hash ON blockchain_records (tx_hash);

CREATE TABLE credit_scores (
	id SERIAL NOT NULL, 
	application_id INTEGER NOT NULL, 
	farmer_id INTEGER NOT NULL, 
	default_probability FLOAT NOT NULL, 
	credit_score_value INTEGER NOT NULL, 
	risk_category VARCHAR(32) NOT NULL, 
	recommended_limit FLOAT NOT NULL, 
	approval_recommendation VARCHAR(32) NOT NULL, 
	required_conditions JSONB, 
	shap_explanation JSONB, 
	created_at TIMESTAMP WITH TIME ZONE DEFAULT now() NOT NULL, 
	updated_at TIMESTAMP WITH TIME ZONE DEFAULT now() NOT NULL, 
	PRIMARY KEY (id), 
	FOREIGN KEY(application_id) REFERENCES loan_applications (id), 
	FOREIGN KEY(farmer_id) REFERENCES farmers (id)
);

CREATE INDEX ix_credit_scores_farmer_id ON credit_scores (farmer_id);

CREATE INDEX ix_credit_scores_application_id ON credit_scores (application_id);

CREATE TABLE iot_readings (
	id SERIAL NOT NULL, 
	sensor_id INTEGER, 
	sensor_code VARCHAR(48) NOT NULL, 
	batch_id INTEGER, 
	batch_code VARCHAR(48) NOT NULL, 
	recorded_at TIMESTAMP WITH TIME ZONE NOT NULL, 
	temperature_c FLOAT NOT NULL, 
	humidity_pct FLOAT NOT NULL, 
	ethylene_ppm FLOAT NOT NULL, 
	vibration_g FLOAT NOT NULL, 
	latitude FLOAT NOT NULL, 
	longitude FLOAT NOT NULL, 
	door_open BOOLEAN NOT NULL, 
	battery_pct FLOAT NOT NULL, 
	condition_mode VARCHAR(48) NOT NULL, 
	is_anomaly BOOLEAN NOT NULL, 
	anomaly_score FLOAT NOT NULL, 
	created_at TIMESTAMP WITH TIME ZONE DEFAULT now() NOT NULL, 
	updated_at TIMESTAMP WITH TIME ZONE DEFAULT now() NOT NULL, 
	PRIMARY KEY (id), 
	FOREIGN KEY(sensor_id) REFERENCES iot_sensors (id), 
	FOREIGN KEY(batch_id) REFERENCES produce_batches (id)
);

CREATE INDEX ix_iot_readings_sensor_code ON iot_readings (sensor_code);

CREATE INDEX ix_iot_readings_recorded_at ON iot_readings (recorded_at);

CREATE INDEX ix_iot_readings_sensor_id ON iot_readings (sensor_id);

CREATE INDEX ix_iot_readings_batch_time ON iot_readings (batch_id, recorded_at);

CREATE INDEX ix_iot_readings_batch_id ON iot_readings (batch_id);

CREATE INDEX ix_iot_readings_batch_code ON iot_readings (batch_code);

CREATE INDEX ix_iot_readings_is_anomaly ON iot_readings (is_anomaly);

CREATE TABLE micro_loans (
	id SERIAL NOT NULL, 
	loan_code VARCHAR(48) NOT NULL, 
	application_id INTEGER NOT NULL, 
	farmer_id INTEGER NOT NULL, 
	principal_amount FLOAT NOT NULL, 
	interest_rate_annual_pct FLOAT NOT NULL, 
	tenure_days INTEGER NOT NULL, 
	total_repayable FLOAT NOT NULL, 
	amount_repaid FLOAT NOT NULL, 
	due_date DATE NOT NULL, 
	status VARCHAR(32) NOT NULL, 
	created_at TIMESTAMP WITH TIME ZONE DEFAULT now() NOT NULL, 
	updated_at TIMESTAMP WITH TIME ZONE DEFAULT now() NOT NULL, 
	is_deleted BOOLEAN NOT NULL, 
	deleted_at TIMESTAMP WITH TIME ZONE, 
	PRIMARY KEY (id), 
	UNIQUE (application_id), 
	FOREIGN KEY(application_id) REFERENCES loan_applications (id), 
	FOREIGN KEY(farmer_id) REFERENCES farmers (id)
);

CREATE INDEX ix_micro_loans_farmer_id ON micro_loans (farmer_id);

CREATE INDEX ix_micro_loans_is_deleted ON micro_loans (is_deleted);

CREATE INDEX ix_micro_loans_status ON micro_loans (status);

CREATE UNIQUE INDEX ix_micro_loans_loan_code ON micro_loans (loan_code);

CREATE TABLE orders (
	id SERIAL NOT NULL, 
	order_code VARCHAR(48) NOT NULL, 
	listing_id INTEGER NOT NULL, 
	batch_id INTEGER NOT NULL, 
	buyer_id INTEGER NOT NULL, 
	farmer_id INTEGER NOT NULL, 
	quantity_quintals FLOAT NOT NULL, 
	agreed_price_per_quintal FLOAT NOT NULL, 
	gross_amount FLOAT NOT NULL, 
	platform_fee FLOAT NOT NULL, 
	net_farmer_payout FLOAT NOT NULL, 
	status VARCHAR(32) NOT NULL, 
	payment_status VARCHAR(32) NOT NULL, 
	dispute_reason TEXT, 
	quality_flag BOOLEAN NOT NULL, 
	created_at TIMESTAMP WITH TIME ZONE DEFAULT now() NOT NULL, 
	updated_at TIMESTAMP WITH TIME ZONE DEFAULT now() NOT NULL, 
	is_deleted BOOLEAN NOT NULL, 
	deleted_at TIMESTAMP WITH TIME ZONE, 
	PRIMARY KEY (id), 
	CONSTRAINT ck_orders_status CHECK (status IN ('pending', 'confirmed', 'in_transit', 'delivered', 'disputed', 'cancelled')), 
	CONSTRAINT ck_orders_payment_status CHECK (payment_status IN ('pending', 'escrow', 'paid', 'refunded')), 
	FOREIGN KEY(listing_id) REFERENCES produce_listings (id), 
	FOREIGN KEY(batch_id) REFERENCES produce_batches (id), 
	FOREIGN KEY(buyer_id) REFERENCES buyers (id), 
	FOREIGN KEY(farmer_id) REFERENCES farmers (id)
);

CREATE INDEX ix_orders_batch_id ON orders (batch_id);

CREATE INDEX ix_orders_buyer_id ON orders (buyer_id);

CREATE INDEX ix_orders_is_deleted ON orders (is_deleted);

CREATE INDEX ix_orders_farmer_id ON orders (farmer_id);

CREATE UNIQUE INDEX ix_orders_order_code ON orders (order_code);

CREATE INDEX ix_orders_status ON orders (status);

CREATE INDEX ix_orders_listing_id ON orders (listing_id);

CREATE TABLE reviews (
	id SERIAL NOT NULL, 
	order_id INTEGER NOT NULL, 
	reviewer_user_id INTEGER, 
	target_role VARCHAR(32) NOT NULL, 
	target_id INTEGER NOT NULL, 
	rating INTEGER NOT NULL, 
	comment TEXT, 
	created_at TIMESTAMP WITH TIME ZONE DEFAULT now() NOT NULL, 
	updated_at TIMESTAMP WITH TIME ZONE DEFAULT now() NOT NULL, 
	PRIMARY KEY (id), 
	CONSTRAINT ck_reviews_rating CHECK (rating >= 1 AND rating <= 5), 
	FOREIGN KEY(order_id) REFERENCES orders (id), 
	FOREIGN KEY(reviewer_user_id) REFERENCES users (id)
);

CREATE INDEX ix_reviews_order_id ON reviews (order_id);

CREATE TABLE transactions (
	id SERIAL NOT NULL, 
	transaction_ref VARCHAR(64) NOT NULL, 
	order_id INTEGER, 
	loan_id INTEGER, 
	payer_user_id INTEGER, 
	payee_user_id INTEGER, 
	tx_type VARCHAR(48) NOT NULL, 
	amount FLOAT NOT NULL, 
	currency VARCHAR(8) NOT NULL, 
	status VARCHAR(32) NOT NULL, 
	created_at TIMESTAMP WITH TIME ZONE DEFAULT now() NOT NULL, 
	updated_at TIMESTAMP WITH TIME ZONE DEFAULT now() NOT NULL, 
	PRIMARY KEY (id), 
	FOREIGN KEY(order_id) REFERENCES orders (id), 
	FOREIGN KEY(loan_id) REFERENCES micro_loans (id), 
	FOREIGN KEY(payer_user_id) REFERENCES users (id), 
	FOREIGN KEY(payee_user_id) REFERENCES users (id)
);

CREATE UNIQUE INDEX ix_transactions_transaction_ref ON transactions (transaction_ref);

CREATE INDEX ix_transactions_order_id ON transactions (order_id);
