import unittest
from unittest.mock import MagicMock, patch

from tasks import MAX_ATTEMPTS, place_order


@patch("tasks.logger")
class PlacementTests(unittest.TestCase):
    def setUp(self):
        self.page = MagicMock()
        self.control = self.page.locator.return_value

    def test_retry_then_receipt(self, logger):
        self.control.is_visible.side_effect = [False, True]
        self.assertEqual(place_order(self.page, 1), 1)
        self.assertEqual(self.control.click.call_count, 2)
        logger.warning.assert_called_once()

    def test_exhaustion_fails_task(self, logger):
        self.control.is_visible.return_value = False
        with self.assertRaisesRegex(RuntimeError, "Order 7 rejected"):
            place_order(self.page, 7)
        self.assertEqual(self.control.click.call_count, MAX_ATTEMPTS)

    def test_uncertain_outcome_never_resubmits(self, logger):
        self.control.first.wait_for.side_effect = TimeoutError
        with self.assertRaises(TimeoutError):
            place_order(self.page, 3)
        self.control.click.assert_called_once()
