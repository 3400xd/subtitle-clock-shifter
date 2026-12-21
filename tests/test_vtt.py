import unittest
from main import shift_vtt


class WebVTT(unittest.TestCase):
    def test_metadata_and_rollover(self):
        src = '\ufeffWEBVTT\r\n\r\nNOTE test\r\n\r\nID\r\n59:59.999 --> 01:00:02.000 align:start\r\nHey'
        self.assertEqual(shift_vtt(src, 1), src.replace('59:59.999', '01:00:00.000').replace('02.000', '02.001'))

    def test_shift_to_zero(self):
        src = 'WEBVTT\n\n00:01.000 --> 00:02.000\nx\n'
        self.assertEqual(shift_vtt(src, -1000), 'WEBVTT\n\n00:00.000 --> 00:01.000\nx\n')
        with self.assertRaises(ValueError):
            shift_vtt(src, -1001)

    def test_invalid(self):
        for line in ('60:00.000 --> 00:02.000', '00:01.000 --> 00:01.000', '00:00,000 --> 00:03.000'):
            with self.assertRaises(ValueError):
                shift_vtt('WEBVTT\n\n' + line + '\nx', 0)
