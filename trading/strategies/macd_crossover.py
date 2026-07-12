import backtrader as bt

from trading.strategies.base import RiskManagedStrategy


class MACDCrossover(RiskManagedStrategy):
    """Momentum entry: go long when the MACD line crosses above its signal
    line, go short on the opposite cross. Stop-loss and target are fixed
    percentages from entry."""

    params = (
        ("fast_period", 12),
        ("slow_period", 26),
        ("signal_period", 9),
        ("stop_loss_pct", 1.5),
        ("target_pct", 3.0),
    )

    def __init__(self):
        super().__init__()
        self.macd = bt.indicators.MACD(
            self.data.close,
            period_me1=self.p.fast_period,
            period_me2=self.p.slow_period,
            period_signal=self.p.signal_period,
        )
        self.crossover = bt.indicators.CrossOver(self.macd.macd, self.macd.signal)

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
