import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

from main import shift_srt


SCRIPT = Path(__file__).resolve().parents[1] / 'main.py'


class ShiftTests(unittest.TestCase):
    def test_positive_offset(self):
        source = '1\n00:00:01,500 --> 00:00:03,000\nHello\n'
        self.assertEqual(shift_srt(source, 500), '1\n00:00:02,000 --> 00:00:03,500\nHello\n')

    def test_multiple_cues_and_formatting(self):
        source = '7\r\n 00:00:01,000  -->  00:00:02,500 \r\nFirst\r\n\r\n9\r\n00:01:00,000 --> 00:01:01,000\r\nSecond\r\n'
        expected = '7\r\n 00:00:00,000  -->  00:00:01,500 \r\nFirst\r\n\r\n9\r\n00:00:59,000 --> 00:01:00,000\r\nSecond\r\n'
        self.assertEqual(shift_srt(source, -1000), expected)

    def test_zero_and_hour_rollover(self):
        source = '1\n00:00:00,000 --> 99:59:59,999\nText\n'
        self.assertEqual(shift_srt(source, 0), source)
        self.assertIn('100:00:00,000', shift_srt(source, 1))

    def test_invalid_inputs(self):
        for source in ('', '1\n00:60:00,000 --> 01:00:00,000\nText\n',
                       '1\n00:00:01.000 --> 00:00:02,000\nText\n',
                       '1\n00:00:02,000 --> 00:00:01,000\nText\n'):
            with self.subTest(source=source), self.assertRaises(ValueError):
                shift_srt(source, 0)

    def test_cli_failure_and_overwrite_protection(self):
        with tempfile.TemporaryDirectory() as directory:
            source = Path(directory) / 'in.srt'
            output = Path(directory) / 'out.srt'
            original = '1\n00:00:00,000 --> 00:00:01,000\nText\n'
            source.write_text(original, encoding='utf-8')

            def run(offset, destination, *options):
                return subprocess.run([sys.executable, str(SCRIPT), str(source), offset,
                                       str(destination), *options], capture_output=True, text=True)

            result = run('-1', output)
            self.assertNotEqual(result.returncode, 0)
            self.assertIn('before zero', result.stderr)
            self.assertFalse(output.exists())
            self.assertEqual(run('+500', output).returncode, 0)
            self.assertIn('00:00:00,500', output.read_text(encoding='utf-8'))
            self.assertNotEqual(run('0', output).returncode, 0)
            self.assertEqual(run('0', output, '--force').returncode, 0)
            self.assertEqual(output.read_text(encoding='utf-8'), original)
            self.assertNotEqual(run('0', source, '--force').returncode, 0)
            self.assertEqual(source.read_text(encoding='utf-8'), original)


if __name__ == '__main__':
    unittest.main()
