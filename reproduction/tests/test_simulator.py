import io
import unittest
from datetime import date, timedelta

from reproduction.fixture import read_prices, write_fixture
from reproduction.protocol import FEE_SCENARIOS_BPS, SPLITS
from reproduction.simulator import Simulator


DAY = date(2020, 1, 1)


class SimulatorTest(unittest.TestCase):
    def test_entry_hold_and_exit_accounting(self):
        sim = Simulator([(DAY + timedelta(days=i), price)
                         for i, price in enumerate((100, 120, 110))], fee_bps=25)
        entry = sim.step(1)
        self.assertEqual(entry.cash, 0)
        self.assertAlmostEqual(entry.units, 1 / (100 * 1.0025))
        self.assertAlmostEqual(entry.fee, entry.traded_notional * 0.0025)
        self.assertAlmostEqual(entry.equity, 1 - entry.fee)
        held = sim.step(None)
        self.assertEqual(held.units, entry.units)
        self.assertEqual(held.turnover, 0)
        self.assertEqual(held.fee, 0)
        self.assertAlmostEqual(held.equity, entry.units * 120)
        exit_mark = sim.step(0)
        self.assertEqual(exit_mark.units, 0)
        self.assertAlmostEqual(exit_mark.cash, entry.units * 110 * 0.9975)
        self.assertAlmostEqual(exit_mark.turnover, 1)
        self.assertTrue(sim.done)

    def test_fixture_rebalances_are_self_financing_at_all_protocol_fees(self):
        prices = io.StringIO()
        write_fixture(prices, io.StringIO())
        closes = [(row.date, row.asset_close) for row in read_prices(io.StringIO(prices.getvalue()))
                  if SPLITS.train.contains(row.date)]
        for fee_bps in FEE_SCENARIOS_BPS:
            sim = Simulator(closes, fee_bps)
            for index, (session, close) in enumerate(closes):
                weight = (0.25, 1, 0.5, 0)[index % 4]
                before = sim.last_mark
                mark = sim.step(weight)
                self.assertEqual(mark.session, session)
                self.assertAlmostEqual(mark.traded_notional, (mark.units - (before.units if before else 0)) * close)
                self.assertAlmostEqual(mark.cash, (before.cash if before else 1) - mark.traded_notional - mark.fee)
                self.assertAlmostEqual(mark.equity, mark.pre_trade_equity - mark.fee)
                self.assertAlmostEqual(mark.units * close / mark.equity, weight)
            self.assertTrue(sim.done)

    def test_invalid_actions_preserve_state(self):
        sim = Simulator([(DAY, 100), (DAY + timedelta(days=1), 110)])
        self.assertIsNone(sim.last_mark)
        first = sim.step(0.5)
        for value in (-0.1, 1.1, float("nan"), float("inf"), True, "0.5"):
            with self.subTest(value=value), self.assertRaises(ValueError):
                sim.step(value)
            self.assertIs(sim.last_mark, first)
            self.assertFalse(sim.done)
        sim.step(None)
        with self.assertRaises(RuntimeError):
            sim.step(0)

    def test_invalid_closes_dates_and_fees(self):
        for closes in ([], [(DAY, 0)], [(DAY, float("inf"))], [(DAY, 1), (DAY, 2)],
                       [(DAY, 1), (DAY - timedelta(days=1), 2)]):
            with self.subTest(closes=closes), self.assertRaises(ValueError):
                Simulator(closes)
        for fee in (-1, 10_000, float("nan")):
            with self.subTest(fee=fee), self.assertRaises(ValueError):
                Simulator([(DAY, 100)], fee)
