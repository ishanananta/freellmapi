import backtrader as bt

from trading.strategies.base import RiskManagedStrategy


class SupportResistanceBreakout(RiskManagedStrategy):
    """Donchian-channel breakout: go long when price closes above the
    highest high of the last `lookback` bars (resistance break), go short
    when it closes below the lowest low (support break). Stop sits at the
    opposite side of the channel; target is a risk-reward multiple."""

    params = (
        ("lookback", 20),
        ("risk_reward", 2.0),
    )

    def __init__(self):
        super().__init__()
        # Exclude the current bar so "resistance"/"support" are prior levels,
        # not a level the current bar itself just set.
        self.resistance = bt.indicators.Highest(self.data.high(-1), period=self.p.lookback)
        self.support = bt.indicators.Lowest(self.data.low(-1), period=self.p.lookback)

    def should_enter_long(self) -> bool:
        return self.data.close[0] > self.resistance[0]

    def should_enter_short(self) -> bool:
        return self.data.close[0] < self.support[0]

    def stop_loss_price(self, entry_price: float, is_long: bool) -> float:
        return float(self.support[0]) if is_long else float(self.resistance[0])

    def target_price(self, entry_price: float, is_long: bool) -> float:
        risk = abs(entry_price - self.stop_loss_price(entry_price, is_long))
        reward = risk * self.p.risk_reward
        return entry_price + reward if is_long else entry_price - reward
