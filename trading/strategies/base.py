import backtrader as bt

from trading.risk.manager import DailyLossLimitBreached, RiskManager


class RiskManagedStrategy(bt.Strategy):
    """Base class every strategy in this module extends.

    Wraps backtrader's bracket orders (entry + stop-loss + target) and
    routes position sizing through a `RiskManager` so every strategy gets
    the same capital-preservation rules for free: no oversized positions,
    and no new trades once the day's loss cap is breached.

    Subclasses implement `should_enter_long`/`should_enter_short` (return
    True/False for the current bar) and `stop_loss_price`/`target_price`
    (return prices for the position about to be opened).
    """

    params = (
        ("risk_manager", None),
    )

    def __init__(self):
        self.risk_manager: RiskManager = self.p.risk_manager
        self._order = None

    def should_enter_long(self) -> bool:
        return False

    def should_enter_short(self) -> bool:
        return False

    def stop_loss_price(self, entry_price: float, is_long: bool) -> float:
        raise NotImplementedError

    def target_price(self, entry_price: float, is_long: bool) -> float:
        raise NotImplementedError

    def notify_order(self, order):
        if order.status in (order.Submitted, order.Accepted):
            return
        if order.status == order.Completed and order.isbuy() and self._order is order:
            self._order = None
        elif order.status == order.Completed and order.issell() and self._order is order:
            self._order = None
        elif order.status in (order.Canceled, order.Margin, order.Rejected):
            self._order = None

    def notify_trade(self, trade):
        if trade.isclosed and self.risk_manager is not None:
            self.risk_manager.record_fill_pnl(trade.pnlcomm)

    def next(self):
        if self.risk_manager is not None:
            open_pnl = self.broker.getvalue() - self.broker.startingcash
            self.risk_manager.update_open_pnl(open_pnl)

        if self._order or self.position:
            return

        entry_price = float(self.data.close[0])

        if self.should_enter_long():
            self._enter(entry_price, is_long=True)
        elif self.should_enter_short():
            self._enter(entry_price, is_long=False)

    def _enter(self, entry_price: float, is_long: bool) -> None:
        stop = self.stop_loss_price(entry_price, is_long)
        target = self.target_price(entry_price, is_long)

        if self.risk_manager is not None:
            try:
                size = self.risk_manager.position_size(entry_price, stop)
            except DailyLossLimitBreached:
                return
            if size <= 0:
                return
        else:
            size = 1

        if is_long:
            self._order = self.buy_bracket(
                size=size, price=entry_price, stopprice=stop, limitprice=target
            )[0]
        else:
            self._order = self.sell_bracket(
                size=size, price=entry_price, stopprice=stop, limitprice=target
            )[0]
