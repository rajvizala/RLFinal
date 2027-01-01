import io
import math
import unittest
from datetime import date, timedelta
from statistics import mean, stdev

from reproduction.baselines import buy_and_hold, compare, summarize
from reproduction.fixture import read_prices, write_fixture
from reproduction.protocol import FEE_SCENARIOS_BPS, SPLITS


class BaselineTest(unittest.TestCase):
    def test_return_math_includes_entry_fee_and_no_exit_fee(self):
        start = date(2020, 1, 1)
        closes = [(start + timedelta(days=i), close) for i, close in enumerate((100, 120, 90))]
        marks = buy_and_hold(closes, 25)
        metrics = summarize(marks)
        first_equity = 1 / 1.0025
        returns = [first_equity - 1, 0.20, -0.25]
        self.assertAlmostEqual(metrics.cumulative_return, 0.9 * first_equity - 1)
        self.assertAlmostEqual(metrics.maximum_drawdown, 0.25)
        self.assertAlmostEqual(metrics.gross_turnover, first_equity)
        self.assertAlmostEqual(metrics.annualized_sharpe, math.sqrt(252) * mean(returns) / stdev(returns))
        self.assertEqual(metrics.sessions, 3)
        self.assertEqual(marks[-1].fee, 0)

    def test_entry_fee_drawdown_and_undefined_sharpe(self):
        start = date(2020, 1, 1)
        marks = buy_and_hold([(start, 100)], 25)
        single = summarize(marks)
        self.assertAlmostEqual(single.maximum_drawdown, 1 - 1 / 1.0025)
        self.assertIsNone(single.annualized_sharpe)
        flat = buy_and_hold([(start, 100), (start + timedelta(days=1), 100)], 0)
        self.assertIsNone(summarize(flat).annualized_sharpe)
        with self.assertRaises(ValueError):
            summarize([])

    def test_aligned_fixture_and_incomplete_calendar_rejection(self):
        stream = io.StringIO()
        write_fixture(stream, io.StringIO())
        prices = read_prices(io.StringIO(stream.getvalue()))
        for fee in FEE_SCENARIOS_BPS:
            ledgers = compare(prices, SPLITS.validation, fee)
            asset, index = ledgers.values()
            self.assertEqual([mark.session for mark in asset], [mark.session for mark in index])
            self.assertEqual(len(asset), 66)
            self.assertNotEqual(asset[-1].equity, index[-1].equity)
        missing = [row for row in prices if row.date != SPLITS.validation.start]
        with self.assertRaises(ValueError):
            compare(missing, SPLITS.validation)
