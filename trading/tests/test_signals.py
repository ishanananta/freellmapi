import pandas as pd
import pytest

from trading.strategies.signals import (
    bollinger_breakout_signal,
    inside_bar_breakout_signal,
    ma_crossover_signal,
    macd_crossover_signal,
    rsi_mean_reversion_signal,
    support_resistance_breakout_signal,
)


def _ohlc_from_closes(closes):
    return pd.DataFrame(
        {
            "open": closes,
            "high": [c * 1.01 for c in closes],
            "low": [c * 0.99 for c in closes],
            "close": closes,
            "volume": [1000] * len(closes),
        }
    )


def test_ma_crossover_signal_detects_bullish_cross():
    closes = [100 - i for i in range(15)] + [85, 84, 83, 82, 150]
    df = _ohlc_from_closes(closes)
    signal = ma_crossover_signal(df, fast_period=3, slow_period=8, stop_loss_pct=1.5, target_pct=3.0)
    assert signal is not None
    assert signal.direction == "LONG"
    assert signal.stop_loss < signal.entry_price < signal.target


def test_ma_crossover_signal_returns_none_with_insufficient_data():
    df = _ohlc_from_closes([100, 101, 102])
    assert ma_crossover_signal(df, fast_period=10, slow_period=30) is None


def test_inside_bar_breakout_signal_detects_long_breakout():
    df = pd.DataFrame(
        {
            "open": [100, 100, 105],
            "high": [110, 105, 112],
            "low": [90, 95, 106],
            "close": [95, 100, 112],
            "volume": [1000, 1000, 1000],
        }
    )
    signal = inside_bar_breakout_signal(df, risk_reward=2.0)
    assert signal is not None
    assert signal.direction == "LONG"
    assert signal.stop_loss == 95  # inside bar's low
    assert signal.target > signal.entry_price


def test_inside_bar_breakout_signal_none_without_inside_bar():
    df = pd.DataFrame(
        {
            "open": [100, 108, 112],
            "high": [110, 118, 120],
            "low": [90, 100, 108],
            "close": [95, 115, 118],
            "volume": [1000, 1000, 1000],
        }
    )
    assert inside_bar_breakout_signal(df) is None


def test_rsi_mean_reversion_signal_detects_oversold_long():
    closes = [100 - i for i in range(20)]
    df = _ohlc_from_closes(closes)
    signal = rsi_mean_reversion_signal(df, rsi_period=14, oversold=30, overbought=70)
    assert signal is not None
    assert signal.direction == "LONG"


def test_bollinger_breakout_signal_detects_upside_breakout():
    closes = [100] * 20 + [130]
    df = _ohlc_from_closes(closes)
    signal = bollinger_breakout_signal(df, period=20, devfactor=2.0)
    assert signal is not None
    assert signal.direction == "LONG"


def test_macd_crossover_signal_returns_none_with_insufficient_data():
    df = _ohlc_from_closes([100, 101, 102])
    assert macd_crossover_signal(df) is None


def test_support_resistance_breakout_signal_detects_resistance_break():
    closes = [100 + (i % 3) for i in range(21)] + [120]
    df = _ohlc_from_closes(closes)
    signal = support_resistance_breakout_signal(df, lookback=20, risk_reward=2.0)
    assert signal is not None
    assert signal.direction == "LONG"
