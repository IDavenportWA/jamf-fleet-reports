import unittest
from datetime import timezone

from jamftk.util import meets_minimum_version, parse_jamf_datetime, version_tuple


class ParseJamfDatetime(unittest.TestCase):
    def test_zulu_timestamp_is_utc_aware(self):
        dt = parse_jamf_datetime("2026-11-30T18:04:05.123Z")
        self.assertEqual(dt.tzinfo, timezone.utc)
        self.assertEqual((dt.year, dt.month, dt.day, dt.hour), (2026, 11, 30, 18))

    def test_naive_timestamp_is_assumed_utc(self):
        self.assertEqual(parse_jamf_datetime("2026-11-30T18:04:05").tzinfo, timezone.utc)

    def test_empty_and_garbage_return_none(self):
        for value in (None, "", "never", "30/11/2026"):
            self.assertIsNone(parse_jamf_datetime(value), value)


class Versions(unittest.TestCase):
    def test_version_tuple_stops_at_non_numeric(self):
        self.assertEqual(version_tuple("14.5"), (14, 5))
        self.assertEqual(version_tuple("13.6.1"), (13, 6, 1))
        self.assertEqual(version_tuple("15.1-beta"), (15,))
        self.assertEqual(version_tuple("unknown"), (0,))

    def test_minimum_pads_shorter_versions(self):
        self.assertTrue(meets_minimum_version("14", "14.0"))
        self.assertTrue(meets_minimum_version("14.0.1", "14"))
        self.assertFalse(meets_minimum_version("13.6.9", "14"))

    def test_minimum_compares_numerically_not_as_text(self):
        self.assertTrue(meets_minimum_version("14.10", "14.9"))


if __name__ == "__main__":
    unittest.main()
