"""Detector measures against values worked out by hand."""
import unittest

from silentguard.evaluation.metrics import confusion_matrix, roc_auc


class DetectorMetrics(unittest.TestCase):
    def test_confusion_matrix(self):
        result = confusion_matrix([1, 1, 1, 0, 0, 0, 0], [1, 1, 0, 1, 0, 0, 0])
        self.assertEqual((result["true_positive"], result["false_negative"],
                          result["false_positive"], result["true_negative"]), (2, 1, 1, 3))
        self.assertAlmostEqual(result["precision"], 2 / 3)
        self.assertAlmostEqual(result["recall"], 2 / 3)
        self.assertAlmostEqual(result["true_negative_rate"], 3 / 4)

    def test_roc_auc_by_hand(self):
        # bad scores 0.9 and 0.4, good 0.4 and 0.1: wins 2 + (0.5 + 1) out of 4
        self.assertAlmostEqual(roc_auc([1, 1, 0, 0], [0.9, 0.4, 0.4, 0.1]), 3.5 / 4)

    def test_roc_auc_extremes(self):
        self.assertEqual(roc_auc([0, 0, 1], [1, 2, 3]), 1.0)
        self.assertEqual(roc_auc([1, 0, 0], [1, 2, 3]), 0.0)
        self.assertEqual(roc_auc([1, 0], [5, 5]), 0.5)

    def test_nothing_to_compare_is_none(self):
        self.assertIsNone(roc_auc([1, 1], [1, 2]))
        self.assertIsNone(confusion_matrix([0], [0])["precision"])

    def test_bad_input_is_rejected(self):
        with self.assertRaises(ValueError):
            roc_auc([1, 0], [1])
        with self.assertRaises(ValueError):
            roc_auc([1, 0], [float("nan"), 1])


if __name__ == "__main__":
    unittest.main()
