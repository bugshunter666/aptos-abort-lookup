import os
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from abortlookup import table
from abortlookup.cli import main
from abortlookup.decode import Abort, explain, parse


class TableTests(unittest.TestCase):
    def test_long_address_normalizes(self):
        long_form = "0x0000000000000000000000000000000000000000000000000000000000000001"
        self.assertEqual(table.normalize_address(long_form), "0x1")

    def test_errors_table_has_the_framework_modules(self):
        modules = table.errors()["modules"]
        self.assertIn("0x1::coin", modules)
        self.assertIn("0x1::object", modules)
        self.assertGreaterEqual(sum(len(m["errors"]) for m in modules.values()), 90)

    def test_categories_come_from_the_framework(self):
        categories = table.categories()
        self.assertEqual(categories["1"]["name"], "INVALID_ARGUMENT")
        self.assertEqual(categories["6"]["name"], "NOT_FOUND")


class ParseTests(unittest.TestCase):
    def test_parses_a_plain_abort_line(self):
        abort = parse("Move abort in 0x1::coin: 0x10006")
        self.assertEqual((abort.address, abort.module, abort.code), ("0x1", "coin", 0x10006))

    def test_parses_the_constant_form(self):
        abort = parse("Move abort in 0x1::coin::EINSUFFICIENT_BALANCE(0x10006)")
        self.assertEqual(abort.code, 0x10006)

    def test_parses_a_long_address(self):
        abort = parse("Move abort in 0x0000000000000000000000000000000000000000000000000000000000000001::coin: 0x6")
        self.assertEqual(abort.module_id, "0x1::coin")

    def test_parses_a_decimal_code(self):
        self.assertEqual(parse("0x1::coin: 6").code, 6)

    def test_rejects_text_without_an_abort(self):
        with self.assertRaises(ValueError):
            parse("transaction failed")


class DecodeTests(unittest.TestCase):
    def test_a_canonical_code_splits_into_category_and_reason(self):
        abort = Abort("0x1", "coin", 0x10006)
        self.assertEqual((abort.category, abort.reason), (1, 6))

    def test_a_small_code_has_no_category(self):
        abort = Abort("0x1", "coin", 6)
        self.assertIsNone(abort.category)
        self.assertEqual(abort.reason, 6)

    def test_explains_a_small_code(self):
        explanation = explain(Abort("0x1", "coin", 6))
        self.assertTrue(explanation.found)
        self.assertEqual(explanation.constant, "EINSUFFICIENT_BALANCE")
        self.assertIn("Not enough coins", explanation.doc)

    def test_explains_the_canonical_form_of_the_same_code(self):
        explanation = explain(Abort("0x1", "coin", 0x10006))
        self.assertTrue(explanation.found)
        self.assertEqual(explanation.constant, "EINSUFFICIENT_BALANCE")
        self.assertEqual(explanation.category_name, "INVALID_ARGUMENT")

    def test_the_table_wins_over_a_wrong_constant_name_in_the_string(self):
        abort = parse("Move abort in 0x1::object::EOBJECT_NOT_FOUND(0x60002)")
        explanation = explain(abort)
        self.assertEqual(explanation.constant, "EOBJECT_DOES_NOT_EXIST")

    def test_unknown_module_is_reported(self):
        explanation = explain(Abort("0x99", "coin", 6))
        self.assertFalse(explanation.found)
        self.assertIn("not in the table", explanation.note)

    def test_unknown_code_is_reported_with_the_known_count(self):
        explanation = explain(Abort("0x1", "coin", 999))
        self.assertFalse(explanation.found)
        self.assertIn("no error constant 999", explanation.note)

    def test_render_carries_the_category_name(self):
        text = explain(Abort("0x1", "coin", 0x10006)).render()
        self.assertIn("INVALID_ARGUMENT", text)
        self.assertIn("EINSUFFICIENT_BALANCE", text)

    def test_render_of_an_unknown_module_is_explicit(self):
        text = explain(Abort("0x7", "mystery", 1)).render()
        self.assertIn("not in the table", text)


class CliTests(unittest.TestCase):
    def test_known_abort_exits_zero(self):
        self.assertEqual(main(["Move abort in 0x1::coin: 0x10006"]), 0)

    def test_unknown_code_exits_one(self):
        self.assertEqual(main(["Move abort in 0x1::coin: 0x9999"]), 1)

    def test_unparsable_text_exits_two(self):
        self.assertEqual(main(["nothing to see"]), 2)


if __name__ == "__main__":
    unittest.main()
