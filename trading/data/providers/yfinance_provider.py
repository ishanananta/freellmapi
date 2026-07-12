from datetime import datetime, timezone

import pandas as pd
import yfinance as yf

from trading.data.providers.base import DataProvider

# NSE tickers on Yahoo Finance carry a ".NS" suffix (e.g. "RELIANCE" -> "RELIANCE.NS").
_NSE_SUFFIX = ".NS"

_INTERVAL_MAP = {
    "1d": "1d",
    "1h": "60m",
    "60m": "60m",
    "15m": "15m",
    "5m": "5m",
    "1m": "1m",
}


class YFinanceProvider(DataProvider):
    """Free, no-credential data source. Good for backtesting and dry-running
    the whole pipeline before wiring up a real broker."""

    def __init__(self, exchange_suffix: str = _NSE_SUFFIX):
        self.exchange_suffix = exchange_suffix

    def _ticker(self, symbol: str) -> str:
        if "." in symbol:
            return symbol
        return f"{symbol}{self.exchange_suffix}"

    def get_historical(
        self, symbol: str, start: str, end: str, interval: str = "1d"
    ) -> pd.DataFrame:
        yf_interval = _INTERVAL_MAP.get(interval, "1d")
        df = yf.download(
            self._ticker(symbol),
            start=start,
            end=end,
            interval=yf_interval,
            auto_adjust=True,
            progress=False,
        )
        if df.empty:
            raise ValueError(f"No historical data returned for {symbol} ({start} to {end})")
        if isinstance(df.columns, pd.MultiIndex):
            df.columns = df.columns.get_level_values(0)
        df = df.rename(columns=str.lower)
        return df[["open", "high", "low", "close", "volume"]]

    def get_quote(self, symbol: str) -> dict:
        ticker = yf.Ticker(self._ticker(symbol))
        fast = ticker.fast_info
        return {
            "symbol": symbol,
            "ltp": float(fast["last_price"]),
            "timestamp": datetime.now(timezone.utc).isoformat(),
        }
