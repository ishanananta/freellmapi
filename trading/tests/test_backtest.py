import numpy as np
import pandas as pd

from trading.backtest.runner import run_backtest
from trading.data.providers.base import DataProvider
from trading.strategies.ma_crossover import MovingAverageCrossover


class FakeDataProvider(DataProvider):
    """No-network data provider for tests: a synthetic price series with a
    clear trend change so MovingAverageCrossover has something to trade."""

    def get_historical(self, symbol, start, end, interval="1d"):
        n = 120
        dates = pd.date_range("2023-01-01", periods=n, freq="D")
        trend = np.concatenate([np.linspace(100, 80, n // 2), np.linspace(80, 140, n - n // 2)])
        noise = np.sin(np.linspace(0, 20, n)) * 0.5
        close = trend + noise
        df = pd.DataFrame(
            {
                "open": close,
                "high": close * 1.005,
                "low": close * 0.995,
                "close": close,
                "volume": np.full(n, 10_000),
            },
            index=dates,
        )
        return df

    def get_quote(self, symbol):
        return {"symbol": symbol, "ltp": 100.0, "timestamp": "2023-01-01T00:00:00Z"}


def test_run_backtest_produces_metrics():
    result = run_backtest(
        provider=FakeDataProvider(),
        symbol="TEST",
        strategy_cls=MovingAverageCrossover,
        start="2023-01-01",
        end="2023-05-01",
        total_capital=100_000,
        max_daily_loss_pct=2.0,
        risk_per_trade_pct=1.0,
        strategy_params={"fast_period": 5, "slow_period": 15},
    )

    assert result.starting_cash == 100_000
    assert isinstance(result.ending_cash, float)
    assert isinstance(result.total_return_pct, float)
    assert isinstance(result.max_drawdown_pct, float)
    assert 0 <= result.win_rate_pct <= 100
    assert result.total_trades >= 0
