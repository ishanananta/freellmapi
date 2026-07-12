from datetime import datetime, timezone

import pandas as pd
import requests

from trading.data.providers.base import DataProvider

_BASE_URL = "https://api.upstox.com/v2"

_INTERVAL_MAP = {
    "1d": "day",
    "1h": "30minute",
    "60m": "30minute",
    "15m": "15minute",
    "5m": "5minute",
    "1m": "1minute",
}


class UpstoxDataProvider(DataProvider):
    """Upstox API v2 data source, called over plain REST (requests) rather
    than a third-party SDK so behavior tracks Upstox's published API docs.

    `symbol` must be an Upstox instrument key, e.g. "NSE_EQ|INE002A01018"
    (Reliance). Look these up once via Upstox's published instrument master
    CSV/JSON and cache them in your own config — this class does not resolve
    trading symbols to instrument keys.
    """

    def __init__(self, access_token: str):
        if not access_token:
            raise ValueError("UPSTOX_ACCESS_TOKEN must be set to use the Upstox data provider")
        self.session = requests.Session()
        self.session.headers.update(
            {
                "Authorization": f"Bearer {access_token}",
                "Accept": "application/json",
            }
        )

    def get_historical(
        self, symbol: str, start: str, end: str, interval: str = "1d"
    ) -> pd.DataFrame:
        upstox_interval = _INTERVAL_MAP.get(interval, "day")
        url = f"{_BASE_URL}/historical-candle/{symbol}/{upstox_interval}/{end}/{start}"
        resp = self.session.get(url, timeout=10)
        resp.raise_for_status()
        payload = resp.json()
        candles = payload.get("data", {}).get("candles", [])
        if not candles:
            raise ValueError(f"No historical data returned for {symbol} ({start} to {end})")
        # Upstox candle rows: [timestamp, open, high, low, close, volume, oi]
        df = pd.DataFrame(
            candles, columns=["timestamp", "open", "high", "low", "close", "volume", "oi"]
        )
        df["timestamp"] = pd.to_datetime(df["timestamp"])
        df = df.set_index("timestamp").sort_index()
        return df[["open", "high", "low", "close", "volume"]]

    def get_quote(self, symbol: str) -> dict:
        url = f"{_BASE_URL}/market-quote/ltp"
        resp = self.session.get(url, params={"instrument_key": symbol}, timeout=10)
        resp.raise_for_status()
        payload = resp.json()
        data = next(iter(payload.get("data", {}).values()), None)
        if data is None:
            raise ValueError(f"No quote returned for {symbol}")
        return {
            "symbol": symbol,
            "ltp": float(data["last_price"]),
            "timestamp": datetime.now(timezone.utc).isoformat(),
        }
