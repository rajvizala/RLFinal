"""Compare synthetic buy-and-hold baselines and summarize marked equity."""

import argparse
import json
import math
from dataclasses import asdict, dataclass
from pathlib import Path
from statistics import mean, stdev

from reproduction.fixture import read_prices, sessions
from reproduction.protocol import FEE_SCENARIOS_BPS, PRIMARY_FEE_BPS, SPLITS
from reproduction.simulator import Simulator


@dataclass(frozen=True)
class Metrics:
    sessions: int
    cumulative_return: float
    maximum_drawdown: float
    gross_turnover: float
    annualized_sharpe: float | None


def summarize(marks):
    """Use one unit of initial cash before the first recorded mark."""
    previous = peak = 1.0
    drawdown = 0.0
    returns = []
    turnover = []
    for mark in marks:
        equity = mark.equity
        if not math.isfinite(equity) or equity <= 0:
            raise ValueError("Equity must be positive and finite")
        session_return = equity / previous - 1
        if not math.isfinite(session_return):
            raise ValueError("Session return exceeds the supported numeric range")
        returns.append(session_return)
        peak = max(peak, equity)
        drawdown = max(drawdown, 1 - equity / peak)
        turnover.append(mark.turnover)
        previous = equity
    if not returns:
        raise ValueError("At least one mark is required")
    volatility = stdev(returns) if len(returns) > 1 else 0
    sharpe = math.sqrt(252) * mean(returns) / volatility if volatility else None
    return Metrics(len(returns), previous - 1, drawdown, math.fsum(turnover), sharpe)


def buy_and_hold(closes, fee_bps=PRIMARY_FEE_BPS):
    simulator = Simulator(closes, fee_bps)
    marks = [simulator.step(1.0)]
    while not simulator.done:
        marks.append(simulator.step(None))
    return tuple(marks)


def compare(prices, window, fee_bps=PRIMARY_FEE_BPS):
    """Return both ledgers on the complete, identical fixture split."""
    selected = tuple(row for row in prices if window.contains(row.date))
    expected = tuple(day for day in sessions() if window.contains(day))
    if not expected or tuple(row.date for row in selected) != expected:
        raise ValueError("Both baselines require the complete ordered split calendar")
    return {
        "buy_and_hold": buy_and_hold(((row.date, row.asset_close) for row in selected), fee_bps),
        "synthetic_index": buy_and_hold(((row.date, row.index_close) for row in selected), fee_bps),
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("prices", type=Path)
    args = parser.parse_args()
    with args.prices.open(encoding="utf-8", newline="") as stream:
        prices = read_prices(stream)
    scenarios = {}
    for fee in FEE_SCENARIOS_BPS:
        ledgers = compare(prices, SPLITS.validation, fee)
        scenarios[fee] = {name: asdict(summarize(marks)) for name, marks in ledgers.items()}
    print(json.dumps({"split": "validation", "synthetic": True, "fee_bps": scenarios},
                     indent=2, allow_nan=False))


if __name__ == "__main__":
    main()
