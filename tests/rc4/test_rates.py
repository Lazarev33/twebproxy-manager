#!/usr/bin/env python3
"""Exercise the same arithmetic the installed monitor uses."""
from pathlib import Path
import subprocess
import unittest

manager = Path(__file__).resolve().parents[2] / 'twebproxy-manager.sh'


class Rates(unittest.TestCase):
    def rates(self, previous, current):
        return subprocess.run(['bash', '-c', 'source "$1"; tui_traffic_rates "$2" "$3"',
                               '_', str(manager), previous, current], capture_output=True, text=True)

    def test_elapsed_time_and_large_64bit_counters(self):
        result = self.rates('abc 1000000000 9007199254740992 100',
                            'abc 3500000000 9007199254741492 1100')
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(result.stdout.strip(), '2.50 200 400')

    def test_unavailable_on_restart_reset_or_missing_sample(self):
        for current in ('def 2000000000 20 30', 'abc 2000000000 2 30',
                        'abc 1000000000 20 30', ''):
            with self.subTest(current=current):
                result = self.rates('abc 1000000000 10 20', current)
                self.assertEqual(result.returncode, 1, result.stderr)
                self.assertEqual(result.stdout, '')


if __name__ == '__main__':
    unittest.main(verbosity=2)
