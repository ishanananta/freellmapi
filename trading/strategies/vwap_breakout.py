import backtrader as bt

from trading.strategies.base import RiskManagedStrategy


class _VWAP(bt.Indicator):
    """Session-cumulative Volume Weighted Average Price. backtrader has no
    built-in VWAP, so this accumulates price*volume / volume from the start
    of the feed — correct for a single-session intraday feed (the common
    case for VWAP strategies); for a multi-day feed it resets only at the
    very first bar, so prefer feeding one trading day at a time."""

    lines = ("vwap",)
    params = (("period", 1),)

    def __init__(self):
        typical_price = (self.data.high + self.data.low + self.data.close) / 3.0
        self._cum_pv = 0.0
        self._cum_vol = 0.0
        self.addminperiod(1)
        self._typical_price = typical_price

    def next(self):
        pv = float(self._typical_price[0]) * float(self.data.volume[0])
        self._cum_pv += pv
        self._cum_vol += float(self.data.volume[0])
        self.lines.vwap[0] = self._cum_pv / self._cum_vol if self._cum_vol else float(self.data.close[0])


class VWAPBreakout(RiskManagedStrategy):
    """Intraday momentum: go long when price crosses above the session
    VWAP, go short when it crosses below. Best fed 1-minute/5-minute bars
    for a single trading session. Stop-loss and target are fixed
    percentages from entry."""

    params = (
        ("stop_loss_pct", 0.5),
        ("target_pct", 1.0),
    )

    def __init__(self):
        super().__init__()
        self.vwap = _VWAP(self.data)
        self.crossover = bt.indicators.CrossOver(self.data.close, self.vwap.vwap)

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
