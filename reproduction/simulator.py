"""Long-only, single-asset close-to-close simulator for synthetic prices."""

import math
from dataclasses import dataclass
from datetime import date
from numbers import Real

from reproduction.protocol import PRIMARY_FEE_BPS


@dataclass(frozen=True)
class Mark:
    session: date
    close: float
    cash: float
    units: float
    pre_trade_equity: float
    traded_notional: float
    fee: float
    equity: float

    @property
    def turnover(self) -> float:
        return abs(self.traded_notional) / self.pre_trade_equity


def finite_real(value, label) -> float:
    if isinstance(value, bool) or not isinstance(value, Real):
        raise ValueError(f"{label} must be a finite real number")
    try:
        value = float(value)
    except OverflowError as error:
        raise ValueError(f"{label} must be a finite real number") from error
    if not math.isfinite(value):
        raise ValueError(f"{label} must be a finite real number")
    return value


class Simulator:
    """Consume one close per step after the caller has chosen its action."""

    def __init__(self, closes, fee_bps=PRIMARY_FEE_BPS):
        validated = []
        for session, close in closes:
            if type(session) is not date or (validated and session <= validated[-1][0]):
                raise ValueError("Sessions must be strictly increasing calendar dates")
            close = finite_real(close, "Close")
            if close <= 0:
                raise ValueError("Close must be positive")
            validated.append((session, close))
        if not validated:
            raise ValueError("At least one close is required")
        fee_bps = finite_real(fee_bps, "Fee basis points")
        if not 0 <= fee_bps < 10_000:
            raise ValueError("Fee basis points must be in [0, 10000)")
        self._closes = tuple(validated)
        self._fee_rate = fee_bps / 10_000
        self._marks = []

    @property
    def last_mark(self) -> Mark | None:
        return self._marks[-1] if self._marks else None

    @property
    def done(self) -> bool:
        return len(self._marks) == len(self._closes)

    def step(self, target_weight: float | None) -> Mark:
        """Execute a post-fee asset weight in [0, 1], or hold with None."""
        if self.done:
            raise RuntimeError("No sessions remain")
        if target_weight is not None:
            target_weight = finite_real(target_weight, "Target weight")
            if not 0 <= target_weight <= 1:
                raise ValueError("Target weight must be in [0, 1]")

        session, close = self._closes[len(self._marks)]
        previous = self.last_mark
        cash, units = (previous.cash, previous.units) if previous else (1.0, 0.0)
        asset = units * close
        pre_trade = cash + asset
        notional = fee = 0.0
        if target_weight is not None:
            gap = target_weight * pre_trade - asset
            signed_rate = math.copysign(self._fee_rate, gap)
            notional = gap / (1 + target_weight * signed_rate)
            fee = self._fee_rate * abs(notional)
            remaining_equity = pre_trade - fee
            cash = (1 - target_weight) * remaining_equity
            units = target_weight * remaining_equity / close

        equity = cash + units * close
        if not all(math.isfinite(value) for value in (pre_trade, units, equity)) or equity <= 0:
            raise ValueError("Portfolio arithmetic exceeded the supported numeric range")
        mark = Mark(session, close, cash, units, pre_trade, notional, fee, equity)
        self._marks.append(mark)
        return mark
