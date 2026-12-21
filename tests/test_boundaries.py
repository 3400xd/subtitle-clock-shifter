import unittest
from main import shift_srt


class HourBoundaries(unittest.TestCase):
    def test_past_99_hours(self):
        source = "1\n99:59:59,999 --> 100:00:00,009\nEnd\n"
        expected = "1\n100:00:00,000 --> 100:00:00,010\nEnd\n"
        self.assertEqual(shift_srt(source, 1), expected)

    def test_underflow_on_later_cue(self):
        source = ("1\n00:00:02,000 --> 00:00:03,000\nA\n\n"
                  "2\n00:00:00,001 --> 00:00:00,900\nB\n")
        with self.assertRaises(ValueError):
            shift_srt(source, -2)
