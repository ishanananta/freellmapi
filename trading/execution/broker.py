from abc import ABC, abstractmethod
from dataclasses import dataclass
from typing import Literal

Side = Literal["BUY", "SELL"]


@dataclass
class Position:
    symbol: str
    quantity: int
    average_price: float
    unrealized_pnl: float


@dataclass
class OrderResult:
    order_id: str
    symbol: str
    side: Side
    quantity: int
    status: str


class Broker(ABC):
    """Common interface for every execution venue (paper, Kite, Upstox)."""

    @abstractmethod
    def place_order(
        self, symbol: str, side: Side, quantity: int, price: float | None = None
    ) -> OrderResult:
        """Place a market order (price=None) or limit order."""

    @abstractmethod
    def get_positions(self) -> list[Position]:
        ...

    @abstractmethod
    def get_balance(self) -> float:
        """Available cash/margin balance."""
