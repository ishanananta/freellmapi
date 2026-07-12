import uuid

from trading.data.providers.base import DataProvider
from trading.execution.broker import Broker, OrderResult, Position, Side


class PaperBroker(Broker):
    """Simulated broker: fills orders instantly at the current quote and
    tracks cash/positions locally. Never touches a real account — this is
    the default so the bot can run start-to-finish without any broker
    credentials or risk of real money loss."""

    def __init__(self, data_provider: DataProvider, starting_cash: float):
        self.data_provider = data_provider
        self.cash = starting_cash
        self._positions: dict[str, Position] = {}

    def place_order(
        self, symbol: str, side: Side, quantity: int, price: float | None = None
    ) -> OrderResult:
        fill_price = price if price is not None else self.data_provider.get_quote(symbol)["ltp"]
        cost = fill_price * quantity

        existing = self._positions.get(symbol)
        if side == "BUY":
            self.cash -= cost
            if existing:
                total_qty = existing.quantity + quantity
                existing.average_price = (
                    existing.average_price * existing.quantity + cost
                ) / total_qty
                existing.quantity = total_qty
            else:
                self._positions[symbol] = Position(symbol, quantity, fill_price, 0.0)
        else:
            self.cash += cost
            if existing:
                existing.quantity -= quantity
                if existing.quantity <= 0:
                    del self._positions[symbol]
            else:
                self._positions[symbol] = Position(symbol, -quantity, fill_price, 0.0)

        return OrderResult(
            order_id=str(uuid.uuid4()),
            symbol=symbol,
            side=side,
            quantity=quantity,
            status="COMPLETE",
        )

    def get_positions(self) -> list[Position]:
        for pos in self._positions.values():
            ltp = self.data_provider.get_quote(pos.symbol)["ltp"]
            pos.unrealized_pnl = (ltp - pos.average_price) * pos.quantity
        return list(self._positions.values())

    def get_balance(self) -> float:
        return self.cash
