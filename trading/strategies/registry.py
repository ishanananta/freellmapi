from dataclasses import dataclass
from typing import Callable

import backtrader as bt

from trading.strategies import signals
from trading.strategies.bollinger_breakout import BollingerBreakout
from trading.strategies.inside_bar_breakout import InsideBarBreakout
from trading.strategies.ma_crossover import MovingAverageCrossover
from trading.strategies.macd_crossover import MACDCrossover
from trading.strategies.rsi_mean_reversion import RSIMeanReversion
from trading.strategies.support_resistance_breakout import SupportResistanceBreakout
from trading.strategies.vwap_breakout import VWAPBreakout


@dataclass(frozen=True)
class StrategyDefinition:
    key: str
    label: str
    description: str
    strategy_cls: type[bt.Strategy]
    signal_fn: Callable
    default_params: dict


STRATEGIES: dict[str, StrategyDefinition] = {
    d.key: d
    for d in [
        StrategyDefinition(
            key="ma_crossover",
            label="Moving Average Crossover",
            description="Trend-following: fast SMA crosses slow SMA.",
            strategy_cls=MovingAverageCrossover,
            signal_fn=signals.ma_crossover_signal,
            default_params={"fast_period": 10, "slow_period": 30, "stop_loss_pct": 1.5, "target_pct": 3.0},
        ),
        StrategyDefinition(
            key="inside_bar_breakout",
            label="Inside Bar Breakout",
            description="Price-action breakout from an inside-bar consolidation.",
            strategy_cls=InsideBarBreakout,
            signal_fn=signals.inside_bar_breakout_signal,
            default_params={"risk_reward": 2.0},
        ),
        StrategyDefinition(
            key="rsi_mean_reversion",
            label="RSI Mean Reversion",
            description="Buy oversold (RSI<30), sell overbought (RSI>70).",
            strategy_cls=RSIMeanReversion,
            signal_fn=signals.rsi_mean_reversion_signal,
            default_params={"rsi_period": 14, "oversold": 30, "overbought": 70, "stop_loss_pct": 1.5, "target_pct": 2.5},
        ),
        StrategyDefinition(
            key="bollinger_breakout",
            label="Bollinger Band Breakout",
            description="Volatility breakout beyond the upper/lower Bollinger Band.",
            strategy_cls=BollingerBreakout,
            signal_fn=signals.bollinger_breakout_signal,
            default_params={"period": 20, "devfactor": 2.0, "risk_reward": 2.0},
        ),
        StrategyDefinition(
            key="macd_crossover",
            label="MACD Crossover",
            description="Momentum: MACD line crosses its signal line.",
            strategy_cls=MACDCrossover,
            signal_fn=signals.macd_crossover_signal,
            default_params={"fast_period": 12, "slow_period": 26, "signal_period": 9, "stop_loss_pct": 1.5, "target_pct": 3.0},
        ),
        StrategyDefinition(
            key="support_resistance_breakout",
            label="Support/Resistance Breakout",
            description="Donchian-channel breakout of the N-bar high/low.",
            strategy_cls=SupportResistanceBreakout,
            signal_fn=signals.support_resistance_breakout_signal,
            default_params={"lookback": 20, "risk_reward": 2.0},
        ),
        StrategyDefinition(
            key="vwap_breakout",
            label="VWAP Breakout (intraday)",
            description="Price crosses the session VWAP. Feed intraday (1m/5m) bars.",
            strategy_cls=VWAPBreakout,
            signal_fn=None,  # intraday-session-scoped; use the backtest engine directly
            default_params={"stop_loss_pct": 0.5, "target_pct": 1.0},
        ),
    ]
}


def get_strategy(key: str) -> StrategyDefinition:
    if key not in STRATEGIES:
        raise ValueError(f"Unknown strategy '{key}'. Available: {', '.join(STRATEGIES)}")
    return STRATEGIES[key]
