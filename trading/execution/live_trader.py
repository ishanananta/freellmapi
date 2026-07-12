import logging
import time
from dataclasses import dataclass
from datetime import datetime, timedelta

from trading.data.providers.base import DataProvider
from trading.execution.broker import Broker
from trading.execution.retry import retry_with_backoff
from trading.risk.manager import DailyLossLimitBreached, RiskManager
from trading.strategies.signals import Signal

logger = logging.getLogger("trading.execution")


@dataclass
class _OpenPosition:
    signal: Signal
    quantity: int


class LiveTrader:
    """Polls `data_provider` for the latest bars, evaluates `signal_fn`
    against them, and routes fills through `broker`. Stops (and targets) are
    managed in software so the same logic works uniformly across the paper
    broker and any real broker's plain order API.

    Network calls (data fetch, order placement) are wrapped with
    exponential-backoff retries so a dropped connection or a broker rate
    limit doesn't crash the loop — a cycle that keeps failing after retries
    is logged and skipped rather than raised, except when placing an entry
    or exit order, where failure is surfaced so it's never silently lost.
    """

    def __init__(
        self,
        symbol: str,
        data_provider: DataProvider,
        broker: Broker,
        risk_manager: RiskManager,
        signal_fn,
        history_window_days: int = 90,
        interval: str = "1d",
    ):
        self.symbol = symbol
        self.data_provider = data_provider
        self.broker = broker
        self.risk_manager = risk_manager
        self.signal_fn = signal_fn
        self.history_window_days = history_window_days
        self.interval = interval
        self._open_position: _OpenPosition | None = None
        self.running = False

    @retry_with_backoff(max_attempts=4, base_delay_seconds=2.0)
    def _fetch_recent_bars(self):
        end = datetime.now()
        start = end - timedelta(days=self.history_window_days)
        return self.data_provider.get_historical(
            self.symbol, start.strftime("%Y-%m-%d"), end.strftime("%Y-%m-%d"), self.interval
        )

    @retry_with_backoff(max_attempts=4, base_delay_seconds=2.0)
    def _fetch_quote(self):
        return self.data_provider.get_quote(self.symbol)

    @retry_with_backoff(max_attempts=3, base_delay_seconds=2.0)
    def _place_order(self, side: str, quantity: int):
        return self.broker.place_order(self.symbol, side, quantity)

    def _check_exit(self, ltp: float) -> None:
        pos = self._open_position
        if pos is None:
            return

        signal = pos.signal
        hit_stop = (
            ltp <= signal.stop_loss if signal.direction == "LONG" else ltp >= signal.stop_loss
        )
        hit_target = (
            ltp >= signal.target if signal.direction == "LONG" else ltp <= signal.target
        )
        if not (hit_stop or hit_target):
            return

        exit_side = "SELL" if signal.direction == "LONG" else "BUY"
        self._place_order(exit_side, pos.quantity)
        realized = (ltp - signal.entry_price) * pos.quantity
        if signal.direction == "SHORT":
            realized = -realized
        self.risk_manager.record_fill_pnl(realized)
        logger.info(
            "%s: exited %s position at %.2f (%s), realized P&L %.2f",
            self.symbol,
            signal.direction,
            ltp,
            "target" if hit_target else "stop",
            realized,
        )
        self._open_position = None

    def _check_entry(self, bars) -> None:
        if self._open_position is not None or self.risk_manager.is_trading_halted():
            return

        signal = self.signal_fn(bars)
        if signal is None:
            return

        try:
            quantity = self.risk_manager.position_size(signal.entry_price, signal.stop_loss)
        except DailyLossLimitBreached as exc:
            logger.warning("%s: skipping entry — %s", self.symbol, exc)
            return
        if quantity <= 0:
            return

        side = "BUY" if signal.direction == "LONG" else "SELL"
        self._place_order(side, quantity)
        self._open_position = _OpenPosition(signal=signal, quantity=quantity)
        logger.info(
            "%s: entered %s %d @ ~%.2f (stop %.2f, target %.2f)",
            self.symbol,
            signal.direction,
            quantity,
            signal.entry_price,
            signal.stop_loss,
            signal.target,
        )

    def run_once(self) -> None:
        try:
            bars = self._fetch_recent_bars()
            quote = self._fetch_quote()
        except Exception:
            logger.exception("%s: data fetch failed after retries, skipping this cycle", self.symbol)
            return

        self.risk_manager.update_open_pnl(
            0.0
            if self._open_position is None
            else (quote["ltp"] - self._open_position.signal.entry_price)
            * self._open_position.quantity
        )
        self._check_exit(quote["ltp"])
        self._check_entry(bars)

    def run_forever(self, poll_interval_seconds: int = 60) -> None:
        self.running = True
        logger.info("%s: live trader started (poll every %ds)", self.symbol, poll_interval_seconds)
        try:
            while self.running:
                self.run_once()
                time.sleep(poll_interval_seconds)
        except KeyboardInterrupt:
            logger.info("%s: live trader stopped by user", self.symbol)
        finally:
            self.running = False

    def stop(self) -> None:
        self.running = False
