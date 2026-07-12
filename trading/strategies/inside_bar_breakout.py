from trading.strategies.base import RiskManagedStrategy


class InsideBarBreakout(RiskManagedStrategy):
    """Price-action breakout: an "inside bar" is one fully contained within
    the prior bar's range (lower high, higher low) — a consolidation the
    ZebraLearn curriculum treats as a breakout setup. Entry triggers when
    price breaks outside the inside bar's range; the stop sits on the
    opposite side of that range, and the target is a fixed risk-reward
    multiple of the stop distance.
    """

    params = (
        ("risk_reward", 2.0),
    )

    def __init__(self):
        super().__init__()
        self._inside_bar_high = None
        self._inside_bar_low = None

    def _is_inside_bar(self) -> bool:
        return (
            self.data.high[-1] < self.data.high[-2]
            and self.data.low[-1] > self.data.low[-2]
        )

    def _update_inside_bar_range(self) -> None:
        if self._is_inside_bar():
            self._inside_bar_high = self.data.high[-1]
            self._inside_bar_low = self.data.low[-1]
        else:
            self._inside_bar_high = None
            self._inside_bar_low = None

    def next(self):
        self._update_inside_bar_range()
        super().next()

    def should_enter_long(self) -> bool:
        return self._inside_bar_high is not None and self.data.close[0] > self._inside_bar_high

    def should_enter_short(self) -> bool:
        return self._inside_bar_low is not None and self.data.close[0] < self._inside_bar_low

    def stop_loss_price(self, entry_price: float, is_long: bool) -> float:
        return self._inside_bar_low if is_long else self._inside_bar_high

    def target_price(self, entry_price: float, is_long: bool) -> float:
        risk = abs(entry_price - self.stop_loss_price(entry_price, is_long))
        reward = risk * self.p.risk_reward
        return entry_price + reward if is_long else entry_price - reward
