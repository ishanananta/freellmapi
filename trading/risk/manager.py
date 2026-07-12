from dataclasses import dataclass, field
from datetime import date


class DailyLossLimitBreached(Exception):
    """Raised when a new trade would be allowed to execute despite the
    day's realized+unrealized loss already exceeding the configured cap."""


@dataclass
class RiskManager:
    """Enforces the two guardrails every ZebraLearn-style strategy needs:

    1. Position sizing — never risk more than `risk_per_trade_pct` of total
       capital on a single trade, sized from the stop-loss distance.
    2. Daily loss cap — once realized+open P&L for the day breaches
       `-max_daily_loss_pct` of capital, refuse any further new positions
       until the next trading day.
    """

    total_capital: float
    max_daily_loss_pct: float
    risk_per_trade_pct: float

    _current_day: date = field(default_factory=date.today, init=False, repr=False)
    _realized_pnl_today: float = field(default=0.0, init=False, repr=False)
    _open_pnl: float = field(default=0.0, init=False, repr=False)

    def _roll_day_if_needed(self, today: date | None = None) -> None:
        today = today or date.today()
        if today != self._current_day:
            self._current_day = today
            self._realized_pnl_today = 0.0

    @property
    def max_daily_loss_amount(self) -> float:
        return self.total_capital * (self.max_daily_loss_pct / 100.0)

    @property
    def daily_pnl(self) -> float:
        return self._realized_pnl_today + self._open_pnl

    def record_fill_pnl(self, realized_pnl: float) -> None:
        """Call when a position is closed and P&L is realized."""
        self._roll_day_if_needed()
        self._realized_pnl_today += realized_pnl

    def update_open_pnl(self, open_pnl: float) -> None:
        """Call on each price tick/bar to mark open positions to market."""
        self._roll_day_if_needed()
        self._open_pnl = open_pnl

    def is_trading_halted(self) -> bool:
        self._roll_day_if_needed()
        return self.daily_pnl <= -self.max_daily_loss_amount

    def position_size(self, entry_price: float, stop_loss_price: float) -> int:
        """Return the number of shares/lots to buy such that a stop-loss hit
        loses at most `risk_per_trade_pct` of total capital.

        Raises DailyLossLimitBreached if today's loss cap is already hit, so
        callers can't accidentally size a trade that should never be placed.
        """
        if self.is_trading_halted():
            raise DailyLossLimitBreached(
                f"Daily loss cap of {self.max_daily_loss_pct}% "
                f"({self.max_daily_loss_amount:.2f}) breached "
                f"(current P&L: {self.daily_pnl:.2f}); no new trades today."
            )

        risk_per_share = abs(entry_price - stop_loss_price)
        if risk_per_share <= 0:
            raise ValueError("entry_price and stop_loss_price must differ to size a position")

        risk_amount = self.total_capital * (self.risk_per_trade_pct / 100.0)
        quantity = int(risk_amount // risk_per_share)
        return max(quantity, 0)
