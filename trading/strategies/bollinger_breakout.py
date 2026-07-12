import backtrader as bt

from trading.strategies.base import RiskManagedStrategy


class BollingerBreakout(RiskManagedStrategy):
    """Volatility breakout: go long when price closes above the upper
    Bollinger Band (momentum expansion), go short when it closes below the
    lower band. Stop sits at the band's midline (the moving average); target
    is a risk-reward multiple of the stop distance."""

    params = (
        ("period", 20),
        ("devfactor", 2.0),
        ("risk_reward", 2.0),
    )

    def __init__(self):
        super().__init__()
        self.bbands = bt.indicators.BollingerBands(
            self.data.close, period=self.p.period, devfactor=self.p.devfactor
        )

    def should_enter_long(self) -> bool:
        return self.data.close[0] > self.bbands.top[0]

    def should_enter_short(self) -> bool:
        return self.data.close[0] < self.bbands.bot[0]

    def stop_loss_price(self, entry_price: float, is_long: bool) -> float:
        return float(self.bbands.mid[0])

    def target_price(self, entry_price: float, is_long: bool) -> float:
        risk = abs(entry_price - self.stop_loss_price(entry_price, is_long))
        reward = risk * self.p.risk_reward
        return entry_price + reward if is_long else entry_price - reward
