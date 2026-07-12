import backtrader as bt

from trading.strategies.base import RiskManagedStrategy


class MovingAverageCrossover(RiskManagedStrategy):
    """Trend-following entry: go long when the fast SMA crosses above the
    slow SMA, go short on the opposite cross. Stop-loss and target are set
    as a fixed percentage away from the entry price.

    Entry: fast_period SMA crosses slow_period SMA.
    Exit: stop-loss / target bracket, or an opposing crossover (handled by
    backtrader's bracket-order OCO group closing the position).
    """

    params = (
        ("fast_period", 10),
        ("slow_period", 30),
        ("stop_loss_pct", 1.5),
        ("target_pct", 3.0),
    )

    def __init__(self):
        super().__init__()
        self.fast_ma = bt.indicators.SMA(self.data.close, period=self.p.fast_period)
        self.slow_ma = bt.indicators.SMA(self.data.close, period=self.p.slow_period)
        self.crossover = bt.indicators.CrossOver(self.fast_ma, self.slow_ma)

    def should_enter_long(self) -> bool:
        return self.crossover[0] > 0

    def should_enter_short(self) -> bool:
        return self.crossover[0] < 0

    def stop_loss_price(self, entry_price: float, is_long: bool) -> float:
        pct = self.p.stop_loss_pct / 100.0
        return entry_price * (1 - pct) if is_long else entry_price * (1 + pct)

    def target_price(self, entry_price: float, is_long: bool) -> float:
        pct = self.p.target_pct / 100.0
        return entry_price * (1 + pct) if is_long else entry_price * (1 - pct)
