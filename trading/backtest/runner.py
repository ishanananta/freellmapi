from dataclasses import dataclass, field
from typing import Any

import backtrader as bt

from trading.data.providers.base import DataProvider
from trading.risk.manager import RiskManager


@dataclass
class BacktestResult:
    starting_cash: float
    ending_cash: float
    total_return_pct: float
    cagr_pct: float
    sharpe_ratio: float | None
    max_drawdown_pct: float
    win_rate_pct: float
    total_trades: int
    won_trades: int
    lost_trades: int
    trade_log: list[dict[str, Any]] = field(default_factory=list)


def run_backtest(
    provider: DataProvider,
    symbol: str,
    strategy_cls: type[bt.Strategy],
    start: str,
    end: str,
    total_capital: float,
    max_daily_loss_pct: float,
    risk_per_trade_pct: float,
    interval: str = "1d",
    strategy_params: dict[str, Any] | None = None,
    commission: float = 0.0003,
) -> BacktestResult:
    """Run `strategy_cls` over `symbol`'s history from `provider` and report
    CAGR, Sharpe ratio, max drawdown, and win rate — the metrics the
    ZebraLearn backtesting workflow asks for."""

    df = provider.get_historical(symbol, start, end, interval)
    feed = bt.feeds.PandasData(dataname=df)

    risk_manager = RiskManager(
        total_capital=total_capital,
        max_daily_loss_pct=max_daily_loss_pct,
        risk_per_trade_pct=risk_per_trade_pct,
    )

    cerebro = bt.Cerebro()
    cerebro.adddata(feed)
    cerebro.broker.setcash(total_capital)
    cerebro.broker.setcommission(commission=commission)
    cerebro.addstrategy(
        strategy_cls, risk_manager=risk_manager, **(strategy_params or {})
    )

    cerebro.addanalyzer(bt.analyzers.SharpeRatio, _name="sharpe", timeframe=bt.TimeFrame.Days)
    cerebro.addanalyzer(bt.analyzers.DrawDown, _name="drawdown")
    cerebro.addanalyzer(bt.analyzers.Returns, _name="returns")
    cerebro.addanalyzer(bt.analyzers.TradeAnalyzer, _name="trades")

    starting_cash = cerebro.broker.getvalue()
    strategies = cerebro.run()
    strat = strategies[0]
    ending_cash = cerebro.broker.getvalue()

    trade_stats = strat.analyzers.trades.get_analysis()
    total_trades = trade_stats.get("total", {}).get("total", 0) or 0
    won_trades = trade_stats.get("won", {}).get("total", 0) or 0
    lost_trades = trade_stats.get("lost", {}).get("total", 0) or 0
    win_rate_pct = (won_trades / total_trades * 100.0) if total_trades else 0.0

    sharpe = strat.analyzers.sharpe.get_analysis().get("sharperatio")
    drawdown = strat.analyzers.drawdown.get_analysis()
    returns = strat.analyzers.returns.get_analysis()

    total_return_pct = (ending_cash / starting_cash - 1.0) * 100.0
    cagr_pct = (returns.get("rnorm100") or 0.0)

    return BacktestResult(
        starting_cash=starting_cash,
        ending_cash=ending_cash,
        total_return_pct=total_return_pct,
        cagr_pct=cagr_pct,
        sharpe_ratio=sharpe,
        max_drawdown_pct=drawdown.get("max", {}).get("drawdown", 0.0) or 0.0,
        win_rate_pct=win_rate_pct,
        total_trades=total_trades,
        won_trades=won_trades,
        lost_trades=lost_trades,
    )
