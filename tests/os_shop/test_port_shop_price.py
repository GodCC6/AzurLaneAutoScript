import unittest

from module.os_shop.item import OS_SHOP_ITEMS, PortShopItem


def item(name, price, row=1, col=3, rows=2):
    """A PortShopItem with the fields that `postprocess()` reads."""
    result = PortShopItem.__new__(PortShopItem)
    result.name = name
    result.price = price
    result.grid_row = row
    result.grid_col = col
    result.grid_rows = rows
    return result


class TestPortShopPricePostprocess(unittest.TestCase):
    """The 2026.12.06 OpsiShop halt: the new bottom-right button covered the price of the last-row
    item, OCR read `OrdnanceTestingReportT3` as 5 instead of 500, so the 115-purple-coin account
    tried to buy it, the game refused, and ALAS clicked item/confirm until TooManyClickError."""

    def test_the_covered_price_from_the_20261206_log_is_restored(self):
        # 2026-12-06 14:40:03 log: `Price_ocr [2500, 1000, 300, 100, 5]` and
        # `OrdnanceTestingReportT3_1x1_PurpleCoins_5`, in shop 4, last row.
        self.assertEqual(OS_SHOP_ITEMS['OrdnanceTestingReportT3'], 500)

        result = item('OrdnanceTestingReportT3', 5).postprocess()

        self.assertEqual(result.price, 500)

    def test_a_price_read_as_zero_is_restored(self):
        result = item('OrdnanceTestingReportT3', 0).postprocess()

        self.assertEqual(result.price, 500)

    def test_an_already_correct_price_is_unchanged(self):
        result = item('OrdnanceTestingReportT3', 500).postprocess()

        self.assertEqual(result.price, 500)

    def test_a_normal_item_is_unchanged(self):
        result = item('OrdnanceTestingReportT3', 5, row=0).postprocess()

        self.assertEqual(result.price, 5)

    def test_an_item_before_the_covering_button_is_unchanged(self):
        result = item('OrdnanceTestingReportT3', 5, col=2).postprocess()

        self.assertEqual(result.price, 5)

    def test_an_item_without_a_reference_price_is_unchanged(self):
        result = item('UnknownItem', 5).postprocess()

        self.assertEqual(result.price, 5)


if __name__ == '__main__':
    unittest.main()