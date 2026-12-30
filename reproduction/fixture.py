"""Generate and ingest the synthetic weekday price and news fixture."""

import csv
import math
from dataclasses import dataclass
from datetime import date, datetime, time, timedelta, timezone
from pathlib import Path
from typing import TextIO

from reproduction.protocol import SPLITS

PRICE_FIELDS = ("date", "close_at", "asset_close", "index_close")
NEWS_FIELDS = ("id", "published_at", "headline")


@dataclass(frozen=True)
class Price:
    date: date
    close_at: datetime
    asset_close: float
    index_close: float


@dataclass(frozen=True)
class News:
    id: str
    published_at: datetime
    headline: str


def sessions():
    day = SPLITS.train.start
    while day < SPLITS.holdout.stop:
        if day.weekday() < 5:
            yield day
        day += timedelta(days=1)


def at_hour(day, hour):
    return datetime.combine(day, time(hour), timezone.utc)


def write_fixture(prices: TextIO, news: TextIO) -> None:
    price_writer = csv.writer(prices, lineterminator="\n")
    news_writer = csv.writer(news, lineterminator="\n")
    price_writer.writerow(PRICE_FIELDS)
    news_writer.writerow(NEWS_FIELDS)
    asset, index = 10_000, 10_000
    headlines = ("Synthetic demand rises", "Synthetic supply expands", "Synthetic outlook steady")
    for i, day in enumerate(sessions()):
        # Integer arithmetic keeps the exported bytes reproducible.
        asset += 9 + (37 * i + 11) % 123 - 61 + (25 if i % 21 < 10 else -25)
        index += 6 + (19 * i + 7) % 53 - 26
        price_writer.writerow((day.isoformat(), at_hour(day, 21).isoformat(), asset, index))
        if i % 3 == 0:
            hour = (15, 21, 22)[(i // 3) % 3]
            headline = headlines[(i // 9 + i // 3) % len(headlines)]
            news_writer.writerow((f"synthetic-{i:03d}", at_hour(day, hour).isoformat(), headline))


def rows(stream, fields):
    reader = csv.reader(stream, strict=True)
    if tuple(next(reader, ())) != fields:
        raise ValueError("Unexpected CSV header")
    for row in reader:
        if len(row) != len(fields):
            raise ValueError(f"Wrong column count on line {reader.line_num}")
        yield row


def utc_timestamp(value):
    parsed = datetime.fromisoformat(value)
    if parsed.utcoffset() != timedelta(0) or parsed.isoformat() != value:
        raise ValueError("Expected canonical UTC timestamp with +00:00 offset")
    return parsed


def read_prices(stream: TextIO) -> tuple[Price, ...]:
    expected = tuple(sessions())
    prices = []
    for i, (day_text, stamp, asset, index) in enumerate(rows(stream, PRICE_FIELDS)):
        day = date.fromisoformat(day_text)
        if day.isoformat() != day_text or i >= len(expected) or day != expected[i]:
            raise ValueError("Price dates must match the ordered fixture calendar")
        close_at = utc_timestamp(stamp)
        if close_at != at_hour(day, 21):
            raise ValueError("Price timestamp must be 21:00 UTC on its session date")
        values = (float(asset), float(index))
        if any(not math.isfinite(value) or value <= 0 for value in values):
            raise ValueError("Closing prices must be positive and finite")
        prices.append(Price(day, close_at, *values))
    if len(prices) != len(expected):
        raise ValueError("Missing price sessions")
    return tuple(prices)


def read_news(stream: TextIO) -> tuple[News, ...]:
    allowed_dates = set(sessions())
    seen = set()
    news = []
    for identifier, stamp, headline in rows(stream, NEWS_FIELDS):
        published_at = utc_timestamp(stamp)
        if published_at.date() not in allowed_dates:
            raise ValueError("News timestamp is outside the fixture calendar")
        if news and published_at < news[-1].published_at:
            raise ValueError("News must be in chronological order")
        if not identifier.strip() or identifier in seen or not headline.strip():
            raise ValueError("News needs a unique identifier and nonempty headline")
        seen.add(identifier)
        news.append(News(identifier, published_at, headline))
    return tuple(news)


def main():
    import argparse

    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output_dir", type=Path)
    output = parser.parse_args().output_dir
    output.mkdir(parents=True, exist_ok=True)
    with (output / "prices.csv").open("w", encoding="utf-8", newline="") as prices:
        with (output / "news.csv").open("w", encoding="utf-8", newline="") as news:
            write_fixture(prices, news)


if __name__ == "__main__":
    main()
