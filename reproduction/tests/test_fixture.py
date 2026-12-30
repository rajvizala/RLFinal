import io
import unittest

from reproduction.fixture import read_news, read_prices, write_fixture


def generated():
    prices, news = io.StringIO(), io.StringIO()
    write_fixture(prices, news)
    return prices.getvalue(), news.getvalue()


class FixtureTest(unittest.TestCase):
    def test_deterministic_round_trip_and_temporal_coverage(self):
        prices, news = generated()
        self.assertEqual((prices, news), generated())
        price_rows = read_prices(io.StringIO(prices))
        news_rows = read_news(io.StringIO(news))
        self.assertEqual(len(price_rows), 262)
        self.assertEqual(len(news_rows), 88)
        self.assertEqual({row.published_at.hour for row in news_rows}, {15, 21, 22})
        self.assertTrue(any(row.asset_close != row.index_close for row in price_rows))

    def test_invalid_price_calendar_values_and_close(self):
        prices, _ = generated()
        lines = prices.splitlines(keepends=True)
        for broken in (
            "".join(lines[:-1]),
            "".join(lines[:2] + [lines[1]] + lines[2:]),
            "".join(lines[:1] + [lines[2], lines[1]] + lines[3:]),
            prices.replace("T21:00:00", "T22:00:00", 1),
            prices.replace("+00:00", "", 1),
            prices.replace(lines[1], lines[1].rsplit(",", 1)[0] + ",NaN\n", 1),
        ):
            with self.subTest(prefix=broken[:90]), self.assertRaises(ValueError):
                read_prices(io.StringIO(broken))

    def test_invalid_news_order_ids_and_timestamps(self):
        _, news = generated()
        lines = news.splitlines(keepends=True)
        for broken in (
            "".join(lines[:2] + [lines[1]] + lines[2:]),
            "".join(lines[:1] + [lines[2], lines[1]] + lines[3:]),
            news.replace("+00:00", "+01:00", 1),
            news.replace("2020-01-01", "2020-01-04", 1),
            news.replace("+00:00", "", 1),
        ):
            with self.subTest(prefix=broken[:90]), self.assertRaises(ValueError):
                read_news(io.StringIO(broken))
