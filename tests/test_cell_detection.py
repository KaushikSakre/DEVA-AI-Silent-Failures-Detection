"""Small hand-made tables: each rule finds its error and leaves clean cells alone."""
import unittest

from silentguard.checks import cell_errors
from silentguard.evaluation.cell_detection import System, measure, normalise, score, true_errors


def rules(rows):
    return cell_errors.detect_by_rule(rows)


class CellRules(unittest.TestCase):
    def test_empty_and_number(self):
        rows = [[str(i)] for i in range(20)] + [["N/A"], ["12 oz"]]
        self.assertEqual(rules(rows)["empty"], {(20, 0)})
        self.assertEqual(rules(rows)["number"], {(21, 0)})

    def test_unused_column_and_mixed_units(self):
        self.assertEqual(rules([["", "a"]] * 10)["empty"], set())
        rows = [["12"]] * 6 + [["12.0 oz."]] * 4
        self.assertEqual(rules(rows)["unit"], {(r, 0) for r in range(6, 10)})
        self.assertEqual(rules([["5%"]] * 10)["unit"], set())

    def test_rare_shape(self):
        rows = [[f"10:{i % 60:02d}"] for i in range(200)] + [["ten past"]]
        self.assertEqual(rules(rows)["shape"], {(200, 0)})

    def test_typo_not_applied_to_numbers(self):
        rows = [["boston", "1000"]] * 6 + [["bostxn", "1001"]]
        self.assertEqual(rules(rows)["typo"], {(6, 0)})

    def test_dependency_outvotes_one_row(self):
        rows = [["a", "x"]] * 10 + [["b", "y"]] * 9 + [["b", "x"]]
        self.assertIn((19, 1), rules(rows)["dependency"])
        self.assertNotIn((0, 1), rules(rows)["dependency"])

    def test_clean_table_has_no_flags(self):
        self.assertEqual(cell_errors.detect([["a", "x"]] * 10 + [["b", "y"]] * 10), set())


class Scoring(unittest.TestCase):
    def test_hand_checked_numbers(self):
        result = score({(0, 0), (1, 0)}, {(0, 0), (2, 0), (3, 0)})
        self.assertEqual((result["precision"], result["recall"], result["f1"]), (0.5, 1 / 3, 0.4))
        self.assertIsNone(score(set(), {(0, 0)})["precision"])

    def test_any_system_can_be_measured_and_cannot_change_the_table(self):
        def careless(rows):
            rows[0][0] = "changed"
            return [(0, 0), (0, 0)]
        table = [["a"]]
        flagged, cost = measure(System(careless, labelled_rows=20, model="x", gpu=True), table)
        self.assertEqual((flagged, table), ({(0, 0)}, [["a"]]))
        self.assertEqual((cost["labelled_rows"], cost["model"], cost["gpu"]), (20, "x", True))

    def test_errors_use_normalised_text(self):
        self.assertEqual(normalise(" a  &amp; b "), "a & b")
        self.assertEqual(true_errors([["a", "b"]], [["a", "c"]]), {(0, 1)})
        with self.assertRaises(ValueError):
            true_errors([["a"]], [["a"], ["b"]])


if __name__ == "__main__":
    unittest.main()
