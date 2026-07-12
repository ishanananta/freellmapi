import backtrader as bt

from trading.strategies.base import RiskManagedStrategy


class RSIMeanReversion(RiskManagedStrategy):
    """Oversold/overbought mean reversion: go long when RSI drops below
    `oversold`, go short when RSI rises above `overbought`. Stop-loss and
    target are fixed percentages from entry."""

    params = (
        ("rsi_period", 14),
        ("oversold", 30),
        ("overbought", 70),
        ("stop_loss_pct", 1.5),
        ("target_pct", 2.5),
    )

    def __init__(self):
        super().__init__()
        self.rsi = bt.indicators.RSI(self.data.close, period=self.p.rsi_period)

    def should_enter_long(self) -> bool:
        return self.rsi[0] < self.p.oversold

    def should_enter_short(self) -> bool:
        return self.rsi[0] > self.p.overbought

    def stop_loss_price(self, entry_price: float, is_long: bool) -> float:
        pct = self.p.stop_loss_pct / 100.0
        return entry_price * (1 - pct) if is_long else entry_price * (1 + pct)

    def target_price(self, entry_price: float, is_long: bool) -> float:
        pct = self.p.target_pct / 100.0
        return entry_price * (1 + pct) if is_long else entry_price * (1 - pct)
