from dataclasses import dataclass, field
from typing import Literal

import numpy as np

Instrument = Literal["CALL", "PUT", "UNDERLYING"]
Position = Literal["LONG", "SHORT"]

_EPS = 1e-6


@dataclass
class OptionLeg:
    """One leg of an F&O strategy.

    `quantity` is the absolute number of shares represented (lots * lot
    size), always positive — direction comes from `position`. For an
    UNDERLYING leg, `premium` is the entry price of the futures/stock
    position and `strike` is unused.
    """

    instrument: Instrument
    position: Position
    strike: float | None
    premium: float
    quantity: int

    def payoff(self, spot: float) -> float:
        sign = 1.0 if self.position == "LONG" else -1.0

        if self.instrument == "UNDERLYING":
            diff = spot - self.premium
        elif self.instrument == "CALL":
            intrinsic = max(spot - (self.strike or 0.0), 0.0)
            diff = intrinsic - self.premium
        else:  # PUT
            intrinsic = max((self.strike or 0.0) - spot, 0.0)
            diff = intrinsic - self.premium

        return sign * diff * self.quantity

    def slope_at_infinity(self) -> float:
        """Rate of change of this leg's payoff as spot -> +infinity. Used to
        detect strategies with theoretically unlimited profit/loss instead
        of relying on the edge of a numeric spot grid."""
        sign = 1.0 if self.position == "LONG" else -1.0
        if self.instrument == "PUT":
            return 0.0  # put intrinsic saturates at 0 as spot grows
        return sign * self.quantity  # CALL and UNDERLYING scale 1:1 with spot


@dataclass
class PayoffAnalysis:
    max_profit: float
    max_profit_unlimited: bool
    max_loss: float
    max_loss_unlimited: bool
    breakeven_points: list[float]
    net_premium: float
    spots: list[float] = field(repr=False)
    payoffs: list[float] = field(repr=False)


@dataclass
class OptionStrategy:
    name: str
    legs: list[OptionLeg]

    def payoff_at_expiry(self, spot: float) -> float:
        return sum(leg.payoff(spot) for leg in self.legs)

    def net_premium(self) -> float:
        """Cash received (positive) or paid (negative) up front from the
        option legs (excludes underlying stock/futures cost)."""
        total = 0.0
        for leg in self.legs:
            if leg.instrument == "UNDERLYING":
                continue
            sign = -1.0 if leg.position == "LONG" else 1.0
            total += sign * leg.premium * leg.quantity
        return total

    def analyze(self, spot_range: tuple[float, float] | None = None, steps: int = 400) -> PayoffAnalysis:
        strikes = [leg.strike for leg in self.legs if leg.strike is not None]
        underlyings = [leg.premium for leg in self.legs if leg.instrument == "UNDERLYING"]
        reference = strikes + underlyings or [100.0]
        center = sum(reference) / len(reference)

        if spot_range is None:
            spot_range = (max(0.0, center * 0.5), center * 1.5)

        # Merge in the exact strike prices: a piecewise-linear option payoff
        # only bends at strikes, so finite max/min/breakeven points always
        # land exactly on one — without this, a plain linspace can miss them
        # by a grid-spacing's worth of error.
        grid = np.linspace(spot_range[0], spot_range[1], steps)
        in_range_strikes = [s for s in strikes if spot_range[0] <= s <= spot_range[1]]
        spots = np.unique(np.concatenate([grid, in_range_strikes]))
        payoffs = np.array([self.payoff_at_expiry(float(s)) for s in spots])

        slope_at_inf = sum(leg.slope_at_infinity() for leg in self.legs)
        unlimited_profit = slope_at_inf > _EPS
        unlimited_loss = slope_at_inf < -_EPS

        max_profit = float(payoffs.max())
        max_loss = float(payoffs.min())

        breakevens: list[float] = []
        for i in range(1, len(spots)):
            y0, y1 = payoffs[i - 1], payoffs[i]
            x0, x1 = spots[i - 1], spots[i]
            if abs(y0) < _EPS:
                breakevens.append(float(x0))
            elif y0 * y1 < 0:
                breakevens.append(float(x0 - y0 * (x1 - x0) / (y1 - y0)))

        return PayoffAnalysis(
            max_profit=max_profit,
            max_profit_unlimited=unlimited_profit,
            max_loss=max_loss,
            max_loss_unlimited=unlimited_loss,
            breakeven_points=breakevens,
            net_premium=self.net_premium(),
            spots=spots.tolist(),
            payoffs=payoffs.tolist(),
        )
