from __future__ import annotations

import unittest

from src.application_tier import validate_order_request


class ValidateOrderRequestTests(unittest.TestCase):
    def test_normalizes_valid_items(self) -> None:
        items = validate_order_request(
            {
                'customer_id': 'c-1',
                'items': [{'sku': 'A', 'quantity': 2, 'unit_price_cents': 100}],
            }
        )
        self.assertEqual(items[0]['sku'], 'A')

    def test_rejects_empty_items(self) -> None:
        with self.assertRaisesRegex(ValueError, 'non-empty list'):
            validate_order_request({'customer_id': 'c-1', 'items': []})


if __name__ == '__main__':
    unittest.main()
