import requests

from trading.execution.broker import Broker, OrderResult, Position, Side
from trading.execution.kite_broker import LiveTradingNotConfirmed

_BASE_URL = "https://api.upstox.com/v2"


class UpstoxBroker(Broker):
    """Places real orders through Upstox API v2 over plain REST. Requires
    `confirm_live=True` for the same reason as `KiteBroker` — it's only set
    by `LiveTrader` after verifying `LIVE_TRADING_ENABLED=true`."""

    def __init__(
        self,
        access_token: str,
        confirm_live: bool = False,
        product: str = "I",
    ):
        if not confirm_live:
            raise LiveTradingNotConfirmed(
                "UpstoxBroker places real orders and must be constructed with confirm_live=True"
            )
        if not access_token:
            raise ValueError("UPSTOX_ACCESS_TOKEN must be set for live trading")

        self.product = product
        self.session = requests.Session()
        self.session.headers.update(
            {
                "Authorization": f"Bearer {access_token}",
                "Accept": "application/json",
                "Content-Type": "application/json",
            }
        )

    def place_order(
        self, symbol: str, side: Side, quantity: int, price: float | None = None
    ) -> OrderResult:
        body = {
            "quantity": quantity,
            "product": self.product,
            "validity": "DAY",
            "price": price or 0,
            "instrument_token": symbol,
            "order_type": "LIMIT" if price else "MARKET",
            "transaction_type": side,
            "disclosed_quantity": 0,
            "trigger_price": 0,
            "is_amo": False,
        }
        resp = self.session.post(f"{_BASE_URL}/order/place", json=body, timeout=10)
        resp.raise_for_status()
        data = resp.json()["data"]
        return OrderResult(
            order_id=data["order_id"],
            symbol=symbol,
            side=side,
            quantity=quantity,
            status="PLACED",
        )

    def get_positions(self) -> list[Position]:
        resp = self.session.get(f"{_BASE_URL}/portfolio/short-term-positions", timeout=10)
        resp.raise_for_status()
        positions = resp.json().get("data", [])
        return [
            Position(
                symbol=p["instrument_token"],
                quantity=p["quantity"],
                average_price=p["average_price"],
                unrealized_pnl=p["unrealised"],
            )
            for p in positions
            if p["quantity"] != 0
        ]

    def get_balance(self) -> float:
        resp = self.session.get(f"{_BASE_URL}/user/get-funds-and-margin", timeout=10)
        resp.raise_for_status()
        data = resp.json()["data"]
        return float(data["equity"]["available_margin"])
