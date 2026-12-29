"""Chronological partitions and fee scenarios for the synthetic study."""

from dataclasses import dataclass
from datetime import date


@dataclass(frozen=True)
class DateRange:
    """Include start and exclude stop."""

    start: date
    stop: date

    def __post_init__(self):
        if type(self.start) is not date or type(self.stop) is not date:
            raise TypeError("Split boundaries must be calendar dates")
        if self.start >= self.stop:
            raise ValueError("A split must have positive duration")

    def contains(self, session: date) -> bool:
        if type(session) is not date:
            raise TypeError("Session must be a calendar date")
        return self.start <= session < self.stop


@dataclass(frozen=True)
class ChronologicalSplits:
    train: DateRange
    validation: DateRange
    holdout: DateRange

    def __post_init__(self):
        if self.train.stop > self.validation.start:
            raise ValueError("Train must end before or at validation start")
        if self.validation.stop > self.holdout.start:
            raise ValueError("Validation must end before or at holdout start")


SPLITS = ChronologicalSplits(
    train=DateRange(date(2020, 1, 1), date(2020, 7, 1)),
    validation=DateRange(date(2020, 7, 1), date(2020, 10, 1)),
    holdout=DateRange(date(2020, 10, 1), date(2021, 1, 1)),
)

PRIMARY_FEE_BPS = 10
FEE_SCENARIOS_BPS = (0, PRIMARY_FEE_BPS, 25)
