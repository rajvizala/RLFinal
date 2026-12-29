"""Check split boundaries and reject ambiguous partitions."""

import unittest
from datetime import date, datetime, timedelta

from reproduction.protocol import ChronologicalSplits, DateRange, SPLITS


class SplitTest(unittest.TestCase):
    def test_each_fixture_date_belongs_to_exactly_one_split(self):
        windows = (SPLITS.train, SPLITS.validation, SPLITS.holdout)
        day = SPLITS.train.start
        while day < SPLITS.holdout.stop:
            self.assertEqual(sum(window.contains(day) for window in windows), 1, day)
            day += timedelta(days=1)

    def test_boundary_belongs_to_later_split(self):
        for earlier, later in (
            (SPLITS.train, SPLITS.validation),
            (SPLITS.validation, SPLITS.holdout),
        ):
            with self.subTest(boundary=earlier.stop):
                self.assertFalse(earlier.contains(earlier.stop))
                self.assertTrue(later.contains(earlier.stop))
        self.assertFalse(SPLITS.holdout.contains(SPLITS.holdout.stop))

    def test_rejects_overlap_at_either_boundary(self):
        early_validation = DateRange(date(2020, 6, 30), SPLITS.validation.stop)
        early_holdout = DateRange(date(2020, 9, 30), SPLITS.holdout.stop)
        for validation, holdout in (
            (early_validation, SPLITS.holdout),
            (SPLITS.validation, early_holdout),
        ):
            with self.subTest(validation=validation, holdout=holdout):
                with self.assertRaises(ValueError):
                    ChronologicalSplits(SPLITS.train, validation, holdout)

    def test_rejects_reordered_splits_even_without_overlap(self):
        with self.assertRaises(ValueError):
            ChronologicalSplits(SPLITS.validation, SPLITS.train, SPLITS.holdout)

    def test_rejects_empty_reversed_and_non_date_boundaries(self):
        with self.assertRaises(ValueError):
            DateRange(SPLITS.train.start, SPLITS.train.start)
        with self.assertRaises(ValueError):
            DateRange(SPLITS.train.stop, SPLITS.train.start)
        with self.assertRaises(TypeError):
            DateRange(datetime(2020, 1, 1), SPLITS.train.stop)
