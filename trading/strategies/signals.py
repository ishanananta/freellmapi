from dataclasses import dataclass
from typing import Literal

import pandas as pd

Direction = Literal["LONG", "SHORT"]


@dataclass
class Signal:
    direction: Direction
    entry_price: float
    stop_loss: float
    target: float


def ma_crossover_signal(
    df: pd.DataFrame,
    fast_period: int = 10,
    slow_period: int = 30,
    stop_loss_pct: float = 1.5,
    target_pct: float = 3.0,
) -> Signal | None:
    """Plain-pandas equivalent of `strategies.ma_crossover.MovingAverageCrossover`,
    used by the live trader so it doesn't need to replay a full backtrader
    Cerebro run on every poll. Returns a signal only if the crossover
    happens on the most recent completed bar."""

    if len(df) < slow_period + 2:
        return None

    fast = df["close"].rolling(fast_period).mean()
    slow = df["close"].rolling(slow_period).mean()

    prev_diff = fast.iloc[-2] - slow.iloc[-2]
    curr_diff = fast.iloc[-1] - slow.iloc[-1]
    entry_price = float(df["close"].iloc[-1])

    if prev_diff <= 0 < curr_diff:
        stop = entry_price * (1 - stop_loss_pct / 100.0)
        target = entry_price * (1 + target_pct / 100.0)
        return Signal("LONG", entry_price, stop, target)

    if prev_diff >= 0 > curr_diff:
        stop = entry_price * (1 + stop_loss_pct / 100.0)
        target = entry_price * (1 - target_pct / 100.0)
        return Signal("SHORT", entry_price, stop, target)

    return None


def inside_bar_breakout_signal(df: pd.DataFrame, risk_reward: float = 2.0) -> Signal | None:
    """Plain-pandas equivalent of `strategies.inside_bar_breakout.InsideBarBreakout`."""

    if len(df) < 3:
        return None

    mother, inside, current = df.iloc[-3], df.iloc[-2], df.iloc[-1]
    is_inside_bar = inside["high"] < mother["high"] and inside["low"] > mother["low"]
    if not is_inside_bar:
        return None

    entry_price = float(current["close"])

    if entry_price > inside["high"]:
        stop = float(inside["low"])
        risk = entry_price - stop
        return Signal("LONG", entry_price, stop, entry_price + risk * risk_reward)

    if entry_price < inside["low"]:
        stop = float(inside["high"])
        risk = stop - entry_price
        return Signal("SHORT", entry_price, stop, entry_price - risk * risk_reward)

    return None


def rsi_mean_reversion_signal(
    df: pd.DataFrame,
    rsi_period: int = 14,
    oversold: float = 30,
    overbought: float = 70,
    stop_loss_pct: float = 1.5,
    target_pct: float = 2.5,
) -> Signal | None:
    if len(df) < rsi_period + 1:
        return None

    delta = df["close"].diff()
    gain = delta.clip(lower=0).rolling(rsi_period).mean()
    loss = (-delta.clip(upper=0)).rolling(rsi_period).mean()
    rs = gain / loss.replace(0, float("nan"))
    rsi = 100 - (100 / (1 + rs))
    current_rsi = rsi.iloc[-1]
    entry_price = float(df["close"].iloc[-1])

    if pd.isna(current_rsi):
        return None

    if current_rsi < oversold:
        stop = entry_price * (1 - stop_loss_pct / 100.0)
        target = entry_price * (1 + target_pct / 100.0)
        return Signal("LONG", entry_price, stop, target)

    if current_rsi > overbought:
        stop = entry_price * (1 + stop_loss_pct / 100.0)
        target = entry_price * (1 - target_pct / 100.0)
        return Signal("SHORT", entry_price, stop, target)

    return None


def bollinger_breakout_signal(
    df: pd.DataFrame, period: int = 20, devfactor: float = 2.0, risk_reward: float = 2.0
) -> Signal | None:
    if len(df) < period + 1:
        return None

    mid = df["close"].rolling(period).mean()
    std = df["close"].rolling(period).std()
    upper = mid + devfactor * std
    lower = mid - devfactor * std
    entry_price = float(df["close"].iloc[-1])

    if entry_price > upper.iloc[-1]:
        stop = float(mid.iloc[-1])
        risk = entry_price - stop
        return Signal("LONG", entry_price, stop, entry_price + risk * risk_reward)

    if entry_price < lower.iloc[-1]:
        stop = float(mid.iloc[-1])
        risk = stop - entry_price
        return Signal("SHORT", entry_price, stop, entry_price - risk * risk_reward)

    return None


def macd_crossover_signal(
    df: pd.DataFrame,
    fast_period: int = 12,
    slow_period: int = 26,
    signal_period: int = 9,
    stop_loss_pct: float = 1.5,
    target_pct: float = 3.0,
) -> Signal | None:
    if len(df) < slow_period + signal_period + 1:
        return None

    fast_ema = df["close"].ewm(span=fast_period, adjust=False).mean()
    slow_ema = df["close"].ewm(span=slow_period, adjust=False).mean()
    macd_line = fast_ema - slow_ema
    signal_line = macd_line.ewm(span=signal_period, adjust=False).mean()

    prev_diff = macd_line.iloc[-2] - signal_line.iloc[-2]
    curr_diff = macd_line.iloc[-1] - signal_line.iloc[-1]
    entry_price = float(df["close"].iloc[-1])

    if prev_diff <= 0 < curr_diff:
        stop = entry_price * (1 - stop_loss_pct / 100.0)
        target = entry_price * (1 + target_pct / 100.0)
        return Signal("LONG", entry_price, stop, target)

    if prev_diff >= 0 > curr_diff:
        stop = entry_price * (1 + stop_loss_pct / 100.0)
        target = entry_price * (1 - target_pct / 100.0)
        return Signal("SHORT", entry_price, stop, target)

    return None


def support_resistance_breakout_signal(
    df: pd.DataFrame, lookback: int = 20, risk_reward: float = 2.0
) -> Signal | None:
    if len(df) < lookback + 2:
        return None

    resistance = df["high"].iloc[-(lookback + 1):-1].max()
    support = df["low"].iloc[-(lookback + 1):-1].min()
    entry_price = float(df["close"].iloc[-1])

    if entry_price > resistance:
        risk = entry_price - support
        return Signal("LONG", entry_price, float(support), entry_price + risk * risk_reward)

    if entry_price < support:
        risk = resistance - entry_price
        return Signal("SHORT", entry_price, float(resistance), entry_price - risk * risk_reward)

    return None
