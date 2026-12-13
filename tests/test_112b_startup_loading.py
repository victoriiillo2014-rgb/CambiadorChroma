import unittest

from app import _minimum_startup_delay_ms


class StartupLoadingTests(unittest.TestCase):
    def test_waits_until_three_seconds_have_elapsed(self):
        self.assertEqual(_minimum_startup_delay_ms(10.0, now=11.0), 2000)
        self.assertEqual(_minimum_startup_delay_ms(10.0, now=12.5), 500)

    def test_does_not_add_delay_when_initialization_takes_three_seconds(self):
        self.assertEqual(_minimum_startup_delay_ms(10.0, now=13.0), 0)

    def test_does_not_add_delay_when_initialization_takes_longer(self):
        self.assertEqual(_minimum_startup_delay_ms(10.0, now=14.0), 0)


if __name__ == "__main__":
    unittest.main()
