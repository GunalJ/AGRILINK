"""Market intelligence, price forecasting, demand/arrivals forecasting, and weather endpoints."""

from typing import Optional

from fastapi import APIRouter, Depends
import pandas as pd
from sqlalchemy.orm import Session

from backend.app.database import get_db
from backend.app.schemas import DemandForecastResponse, PriceForecastRequest, PriceForecastResponse
from backend.app.services.demand_forecast_service import get_demand_forecast
from backend.app.services.price_forecast_service import get_price_forecast
from ml.config import DATA_PROCESSED_DIR

router = APIRouter(prefix="/market", tags=["Market Intelligence & Forecasts"])


@router.get("/prices")
def get_market_prices(
    crop: Optional[str] = None,
    mandi: Optional[str] = None,
    days: int = 30,
):
    """Return recent cleaned Agmarknet/e-NAM-style market prices and arrivals."""
    path = DATA_PROCESSED_DIR / "market_cleaned.csv"
    if not path.exists():
        return []
    df = pd.read_csv(path)
    df["date"] = pd.to_datetime(df["date"])
    if crop:
        df = df[df["crop"].str.lower() == crop.lower()]
    if mandi:
        df = df[df["mandi"].str.lower() == mandi.lower()]
    if df.empty:
        return []
    cutoff = df["date"].max() - pd.Timedelta(days=days)
    df = df[df["date"] >= cutoff].sort_values("date")
    df["date"] = df["date"].dt.strftime("%Y-%m-%d")
    return df.tail(300).to_dict(orient="records")


@router.get("/weather")
def get_weather_data(district: Optional[str] = None, days: int = 14):
    """Return historical & Open-Meteo forecast weather records."""
    path = DATA_PROCESSED_DIR / "weather_cleaned.csv"
    if not path.exists():
        return []
    df = pd.read_csv(path)
    df["weather_date"] = pd.to_datetime(df["weather_date"])
    if district:
        df = df[df["district"].str.lower() == district.lower()]
    cutoff = df["weather_date"].max() - pd.Timedelta(days=days)
    df = df[df["weather_date"] >= cutoff].sort_values("weather_date")
    df["weather_date"] = df["weather_date"].dt.strftime("%Y-%m-%d")
    return df.to_dict(orient="records")


@router.post("/forecast/price", response_model=PriceForecastResponse)
def forecast_price(payload: PriceForecastRequest, db: Session = Depends(get_db)):
    """Forecast mandi modal prices for 1, 3, and 7 days with confidence intervals and SHAP drivers."""
    return get_price_forecast(crop=payload.crop, mandi=payload.mandi, horizons=payload.horizons, db=db)


@router.get("/forecast/demand", response_model=DemandForecastResponse)
def forecast_demand(crop: str = "Tomato", mandi: str = "Nashik APMC", db: Session = Depends(get_db)):
    """Forecast mandi arrivals, buyer demand, and supply pressure."""
    return get_demand_forecast(crop=crop, mandi=mandi, db=db)
