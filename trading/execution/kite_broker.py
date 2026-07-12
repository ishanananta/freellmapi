from kiteconnect import KiteConnect

from trading.execution.broker import Broker, OrderResult, Position, Side


class LiveTradingNotConfirmed(Exception):
    """Raised when code tries to construct a real-money broker without
    explicitly confirming it understands orders will be real."""


class KiteBroker(Broker):
    """Places real orders through Zerodha Kite Connect. Requires
    `confirm_live=True` so this can never be instantiated by accident —
    that flag is only set by `LiveTrader` after it has verified
    `LIVE_TRADING_ENABLED=true` in settings."""

    def __init__(
        self,
        api_key: str,
        access_token: str,
        confirm_live: bool = False,
        exchange: str = "NSE",
        product: str = "MIS",
    ):
        if not confirm_live:
            raise LiveTradingNotConfirmed(
                "KiteBroker places real orders and must be constructed with confirm_live=True"
            )
        if not api_key or not access_token:
            raise ValueError("KITE_API_KEY and KITE_ACCESS_TOKEN must be set for live trading")

        self.exchange = exchange
        self.product = product
        self.kite = KiteConnect(api_key=api_key)
        self.kite.set_access_token(access_token)

    def place_order(
        self, symbol: str, side: Side, quantity: int, price: float | None = None
    ) -> OrderResult:
        order_type = self.kite.ORDER_TYPE_LIMIT if price else self.kite.ORDER_TYPE_MARKET
        transaction_type = (
            self.kite.TRANSACTION_TYPE_BUY if side == "BUY" else self.kite.TRANSACTION_TYPE_SELL
        )
        order_id = self.kite.place_order(
            variety=self.kite.VARIETY_REGULAR,
            exchange=self.exchange,
            tradingsymbol=symbol,
            transaction_type=transaction_type,
            quantity=quantity,
            order_type=order_type,
            product=self.product,
            price=price,
        )
        order = self.kite.order_history(order_id)[-1]
        return OrderResult(
            order_id=str(order_id),
            symbol=symbol,
            side=side,
            quantity=quantity,
            status=order.get("status", "UNKNOWN"),
        )

    def get_positions(self) -> list[Position]:
        positions = self.kite.positions()["net"]
        return [
            Position(
                symbol=p["tradingsymbol"],
                quantity=p["quantity"],
                average_price=p["average_price"],
                unrealized_pnl=p["unrealised"],
            )
            for p in positions
            if p["quantity"] != 0
        ]

    def get_balance(self) -> float:
        margins = self.kite.margins(segment="equity")
        return float(margins["available"]["live_balance"])
