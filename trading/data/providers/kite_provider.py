from datetime import datetime, timezone

import pandas as pd
from kiteconnect import KiteConnect

from trading.data.providers.base import DataProvider

_INTERVAL_MAP = {
    "1d": "day",
    "1h": "60minute",
    "60m": "60minute",
    "15m": "15minute",
    "5m": "5minute",
    "1m": "minute",
}


class KiteDataProvider(DataProvider):
    """Zerodha Kite Connect data source for NSE/BSE.

    Requires an `instrument_token` per symbol for historical candles, so
    callers must pass Kite's numeric token as `symbol` (or a "EXCHANGE:TRADINGSYMBOL"
    string handled via `get_quote`, which accepts trading symbols directly).
    """

    def __init__(self, api_key: str, access_token: str, exchange: str = "NSE"):
        if not api_key or not access_token:
            raise ValueError(
                "KITE_API_KEY and KITE_ACCESS_TOKEN must be set to use the Kite data provider"
            )
        self.exchange = exchange
        self.kite = KiteConnect(api_key=api_key)
        self.kite.set_access_token(access_token)
        self._instrument_cache: dict[str, int] = {}

    def _resolve_instrument_token(self, symbol: str) -> int:
        if symbol.isdigit():
            return int(symbol)
        if symbol in self._instrument_cache:
            return self._instrument_cache[symbol]
        for instrument in self.kite.instruments(self.exchange):
            self._instrument_cache[instrument["tradingsymbol"]] = instrument["instrument_token"]
        if symbol not in self._instrument_cache:
            raise ValueError(f"Could not resolve instrument token for {symbol} on {self.exchange}")
        return self._instrument_cache[symbol]

    def get_historical(
        self, symbol: str, start: str, end: str, interval: str = "1d"
    ) -> pd.DataFrame:
        token = self._resolve_instrument_token(symbol)
        candles = self.kite.historical_data(
            instrument_token=token,
            from_date=start,
            to_date=end,
            interval=_INTERVAL_MAP.get(interval, "day"),
        )
        if not candles:
            raise ValueError(f"No historical data returned for {symbol} ({start} to {end})")
        df = pd.DataFrame(candles).set_index("date")
        return df[["open", "high", "low", "close", "volume"]]

    def get_quote(self, symbol: str) -> dict:
        key = symbol if ":" in symbol else f"{self.exchange}:{symbol}"
        quote = self.kite.quote(key)[key]
        return {
            "symbol": symbol,
            "ltp": float(quote["last_price"]),
            "timestamp": datetime.now(timezone.utc).isoformat(),
        }
