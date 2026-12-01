.PHONY: setup pipeline train evaluate test backend dashboard frontend-build iot docker-up

setup:
	pip install -r requirements.txt

pipeline:
	python -m ml.data_pipeline
	python -m ml.feature_engineering

train:
	python -m ml.train_price_model
	python -m ml.train_demand_model
	python -m ml.train_spoilage_model
	python -m ml.train_credit_model
	python -m ml.evaluate_models

backend:
	uvicorn backend.app.main:app --host 0.0.0.0 --port 8000 --reload

dashboard:
	streamlit run dashboard/app.py --server.port 8501

frontend-build:
	cd frontend && npm install && npm run build

iot:
	python -m iot.sensor_simulator --cycles 5 --interval 1

test:
	pytest -v

docker-up:
	docker-compose up --build
