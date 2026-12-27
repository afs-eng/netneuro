from datetime import UTC, date, datetime, timedelta, timezone
from unittest import TestCase
from zoneinfo import ZoneInfo

from .payout_calendar import cycle_for_completion

BRASILIA = ZoneInfo('America/Sao_Paulo')


class PayoutCalendarTests(TestCase):
    def test_first_cycle_starts_in_january_and_includes_cutoff(self):
        cutoff = datetime(2027, 1, 20, 17, tzinfo=BRASILIA)
        for completed_at in (datetime(2027, 1, 1, tzinfo=BRASILIA),
                             cutoff - timedelta(microseconds=1), cutoff):
            with self.subTest(completed_at=completed_at):
                cycle = cycle_for_completion(completed_at)
                self.assertEqual(cycle.starts_at, datetime(2027, 1, 1, tzinfo=BRASILIA))
                self.assertTrue(cycle.start_inclusive)
                self.assertEqual(cycle.ends_at, cutoff)
                self.assertEqual(cycle.invoice_deadline_at,
                                 datetime(2027, 1, 21, tzinfo=BRASILIA))
                self.assertEqual(cycle.expected_payment_date, date(2027, 2, 5))

    def test_one_microsecond_after_cutoff_moves_to_next_cycle(self):
        cutoff = datetime(2027, 1, 20, 17, tzinfo=BRASILIA)
        cycle = cycle_for_completion(cutoff + timedelta(microseconds=1))
        self.assertEqual(cycle.starts_at, cutoff)
        self.assertFalse(cycle.start_inclusive)
        self.assertEqual(cycle.ends_at, datetime(2027, 2, 20, 17, tzinfo=BRASILIA))
        self.assertEqual(cycle.invoice_deadline_at, datetime(2027, 2, 21, tzinfo=BRASILIA))
        self.assertEqual(cycle.expected_payment_date, date(2027, 3, 5))

    def test_after_cutoff_and_next_day_have_same_cycle(self):
        expected = cycle_for_completion(datetime(2027, 1, 20, 18, tzinfo=BRASILIA))
        for completed_at in (datetime(2027, 1, 20, 23, 59, 59, tzinfo=BRASILIA),
                             datetime(2027, 1, 21, tzinfo=BRASILIA)):
            self.assertEqual(cycle_for_completion(completed_at), expected)

    def test_cycles_are_contiguous_and_cutoff_belongs_only_to_previous(self):
        for year, month in ((2027, 1), (2027, 2), (2027, 12), (2028, 2)):
            with self.subTest(year=year, month=month):
                cutoff = datetime(year, month, 20, 17, tzinfo=BRASILIA)
                previous = cycle_for_completion(cutoff)
                following = cycle_for_completion(cutoff + timedelta(microseconds=1))
                self.assertEqual(previous.ends_at, following.starts_at)
                self.assertFalse(following.start_inclusive)
                self.assertLess(previous.ends_at, following.ends_at)

    def test_same_instant_in_other_timezones_has_same_cycle(self):
        for hour in (17, 18):
            completed_at = datetime(2027, 1, 20, hour, tzinfo=BRASILIA)
            expected = cycle_for_completion(completed_at)
            for other_zone in (UTC, timezone(timedelta(hours=9))):
                with self.subTest(hour=hour, zone=other_zone):
                    cycle = cycle_for_completion(completed_at.astimezone(other_zone))
                    self.assertEqual(cycle, expected)
                    self.assertEqual(cycle.ends_at.tzinfo, BRASILIA)

    def test_first_cycle_boundary_is_checked_in_brasilia_not_utc(self):
        with self.assertRaises(ValueError):
            cycle_for_completion(datetime(2027, 1, 1, 2, 59, 59, tzinfo=UTC))
        cycle = cycle_for_completion(datetime(2027, 1, 1, 3, tzinfo=UTC))
        self.assertTrue(cycle.start_inclusive)
        with self.assertRaises(ValueError):
            cycle_for_completion(datetime(2026, 12, 20, 17, tzinfo=BRASILIA))

    def test_naive_completion_is_rejected(self):
        with self.assertRaises(ValueError):
            cycle_for_completion(datetime(2027, 1, 20, 17))

    def test_non_datetime_completion_is_rejected(self):
        for value in (None, date(2027, 1, 20), '2027-01-20T17:00:00-03:00'):
            with self.subTest(value=value), self.assertRaises(TypeError):
                cycle_for_completion(value)

    def test_december_payment_rolls_to_next_year(self):
        cycle = cycle_for_completion(datetime(2027, 12, 20, 17, tzinfo=BRASILIA))
        self.assertEqual(cycle.expected_payment_date, date(2028, 1, 5))
        following = cycle_for_completion(datetime(2027, 12, 20, 18, tzinfo=BRASILIA))
        self.assertEqual(following.ends_at, datetime(2028, 1, 20, 17, tzinfo=BRASILIA))
        self.assertEqual(following.expected_payment_date, date(2028, 2, 5))

    def test_february_regular_and_leap_year(self):
        for year, last_day in ((2027, 28), (2028, 29)):
            cycle = cycle_for_completion(datetime(year, 2, last_day, 18, tzinfo=BRASILIA))
            self.assertEqual(cycle.starts_at, datetime(year, 2, 20, 17, tzinfo=BRASILIA))
            self.assertEqual(cycle.ends_at, datetime(year, 3, 20, 17, tzinfo=BRASILIA))
            self.assertEqual(cycle.expected_payment_date, date(year, 4, 5))

    def test_invoice_deadline_is_exclusive_and_timezone_independent(self):
        cycle = cycle_for_completion(datetime(2027, 1, 20, 17, tzinfo=BRASILIA))
        deadline = datetime(2027, 1, 21, tzinfo=BRASILIA)
        for received_at, expected in ((deadline - timedelta(microseconds=1), True),
                                      (deadline, False),
                                      (deadline + timedelta(microseconds=1), False)):
            for value in (received_at, received_at.astimezone(UTC)):
                with self.subTest(value=value):
                    self.assertEqual(cycle.is_before_invoice_deadline(value), expected)

    def test_invoice_receipt_without_timezone_is_rejected(self):
        cycle = cycle_for_completion(datetime(2027, 1, 20, 17, tzinfo=BRASILIA))
        with self.assertRaises(ValueError):
            cycle.is_before_invoice_deadline(datetime(2027, 1, 20, 23))

    def test_expected_payment_date_is_not_shifted_for_weekends(self):
        cycle = cycle_for_completion(datetime(2027, 5, 20, 17, tzinfo=BRASILIA))
        self.assertEqual(cycle.expected_payment_date, date(2027, 6, 5))
        self.assertEqual(cycle.expected_payment_date.weekday(), 5)
