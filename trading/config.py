import os
from dataclasses import dataclass

from dotenv import load_dotenv

load_dotenv()


def _float_env(name: str, default: float) -> float:
    value = os.getenv(name)
    return float(value) if value else default


def _bool_env(name: str, default: bool) -> bool:
    value = os.getenv(name)
    if value is None:
        return default
    return value.strip().lower() in ("1", "true", "yes", "on")


@dataclass(frozen=True)
class Settings:
    total_capital: float
    max_daily_loss_pct: float
    risk_per_trade_pct: float

    data_provider: str
    broker: str
    live_trading_enabled: bool

    kite_api_key: str
    kite_api_secret: str
    kite_access_token: str

    upstox_api_key: str
    upstox_api_secret: str
    upstox_access_token: str

    freellmapi_base_url: str
    freellmapi_api_key: str
    freellmapi_model: str


def load_settings() -> Settings:
    return Settings(
        total_capital=_float_env("TOTAL_CAPITAL", 100_000.0),
        max_daily_loss_pct=_float_env("MAX_DAILY_LOSS_PCT", 2.0),
        risk_per_trade_pct=_float_env("RISK_PER_TRADE_PCT", 1.0),
        data_provider=os.getenv("DATA_PROVIDER", "yfinance").strip().lower(),
        broker=os.getenv("BROKER", "paper").strip().lower(),
        live_trading_enabled=_bool_env("LIVE_TRADING_ENABLED", False),
        kite_api_key=os.getenv("KITE_API_KEY", ""),
        kite_api_secret=os.getenv("KITE_API_SECRET", ""),
        kite_access_token=os.getenv("KITE_ACCESS_TOKEN", ""),
        upstox_api_key=os.getenv("UPSTOX_API_KEY", ""),
        upstox_api_secret=os.getenv("UPSTOX_API_SECRET", ""),
        upstox_access_token=os.getenv("UPSTOX_ACCESS_TOKEN", ""),
        freellmapi_base_url=os.getenv("FREELLMAPI_BASE_URL", "http://localhost:3001/v1"),
        freellmapi_api_key=os.getenv("FREELLMAPI_API_KEY", ""),
        freellmapi_model=os.getenv("FREELLMAPI_MODEL", "auto"),
    )
