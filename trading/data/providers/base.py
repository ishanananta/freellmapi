from abc import ABC, abstractmethod

import pandas as pd


class DataProvider(ABC):
    """Common interface every market data source implements.

    Historical data is returned as a DataFrame indexed by datetime with
    columns open/high/low/close/volume (backtrader's expected shape), so any
    provider can be swapped into the backtester or live feed without the
    caller changing.
    """

    @abstractmethod
    def get_historical(
        self, symbol: str, start: str, end: str, interval: str = "1d"
    ) -> pd.DataFrame:
        """Return OHLCV history for `symbol` between `start`/`end` (YYYY-MM-DD)."""

    @abstractmethod
    def get_quote(self, symbol: str) -> dict:
        """Return a live/last-traded-price quote: {"symbol", "ltp", "timestamp"}."""
