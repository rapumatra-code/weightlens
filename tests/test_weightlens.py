import json
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from weightlens.audit import (audit, cosine, gini, hhi, jaccard_topk,
                              load_snapshot, top_share, weights_from_csv)
from weightlens.demo_data import synthetic_snapshot
from weightlens.report import render_html


def snap(neurons, weights):
    return load_snapshot(json.dumps(
        {"netuid": 1, "block": 100, "neurons": neurons, "weights": weights}))


class Metrics(unittest.TestCase):
    def test_gini_equal_is_zero(self):
        self.assertAlmostEqual(gini([1, 1, 1, 1]), 0.0, places=6)

    def test_gini_concentrated_high(self):
        self.assertGreater(gini([100, 1, 1, 1]), 0.7)

    def test_hhi_single_holder(self):
        self.assertAlmostEqual(hhi([5]), 1.0)

    def test_top_share(self):
        self.assertAlmostEqual(top_share([50, 30, 20], k=2), 0.8)

    def test_cosine_identical(self):
        self.assertAlmostEqual(cosine({1: 0.5, 2: 0.5}, {1: 0.5, 2: 0.5}), 1.0)

    def test_cosine_disjoint(self):
        self.assertEqual(cosine({1: 1.0}, {2: 1.0}), 0.0)

    def test_jaccard(self):
        self.assertAlmostEqual(
            jaccard_topk({1: 3, 2: 2}, {1: 3, 3: 2}, k=2), 1 / 3)


class Loading(unittest.TestCase):
    def test_duplicate_uid_rejected(self):
        with self.assertRaises(ValueError):
            snap([{"uid": 1}, {"uid": 1}], {})

    def test_negative_stake_rejected(self):
        with self.assertRaises(ValueError):
            snap([{"uid": 1, "stake": -1}], {})

    def test_csv_weights(self):
        w = weights_from_csv("validator_uid,miner_uid,weight\n0,5,0.5\n0,6,0\n")
        self.assertEqual(w, {0: {5: 0.5}})

    def test_csv_bad_header(self):
        with self.assertRaises(ValueError):
            weights_from_csv("a,b,c\n1,2,3\n")


class AuditFlags(unittest.TestCase):
    def base_neurons(self):
        return ([{"uid": v, "validator_permit": True, "stake": 1000}
                 for v in range(3)] +
                [{"uid": m, "stake": 0, "incentive": 0.1}
                 for m in range(3, 13)])

    def test_self_weighting_flagged(self):
        s = snap(self.base_neurons(),
                 {"0": {"0": 0.5, "3": 0.5}, "1": {"4": 1.0},
                  "2": {"5": 0.5, "6": 0.5}})
        codes = [f["code"] for f in audit(s)["findings"]]
        self.assertIn("SELF_WEIGHTING", codes)

    def test_near_identical_flagged(self):
        row = {str(m): 0.1 for m in range(3, 13)}
        s = snap(self.base_neurons(), {"0": row, "1": dict(row),
                                       "2": {"3": 1.0}})
        codes = [f["code"] for f in audit(s)["findings"]]
        self.assertIn("NEAR_IDENTICAL_WEIGHTS", codes)

    def test_inactive_validator_flagged(self):
        s = snap(self.base_neurons(),
                 {"0": {"3": 0.5, "4": 0.5}, "1": {"5": 0.5, "6": 0.5}})
        codes = [f["code"] for f in audit(s)["findings"]]
        self.assertIn("INACTIVE_VALIDATOR", codes)

    def test_clean_snapshot_low_score(self):
        neurons = ([{"uid": v, "validator_permit": True, "stake": 1000}
                    for v in range(2)] +
                   [{"uid": m, "incentive": 0.05} for m in range(2, 22)])
        s = snap(neurons, {"0": {str(m): 1.0 for m in range(2, 12)},
                           "1": {str(m): 1.0 for m in range(12, 22)}})
        result = audit(s)
        self.assertEqual(result["risk_score"], 0)
        self.assertEqual(result["findings"], [])

    def test_demo_plants_detected(self):
        s = load_snapshot(json.dumps(synthetic_snapshot()))
        result = audit(s)
        codes = {f["code"] for f in result["findings"]}
        self.assertIn("NEAR_IDENTICAL_WEIGHTS", codes)
        self.assertIn("SELF_WEIGHTING", codes)
        self.assertIn("INACTIVE_VALIDATOR", codes)
        self.assertGreater(result["risk_score"], 0)

    def test_demo_deterministic(self):
        self.assertEqual(synthetic_snapshot(), synthetic_snapshot())

    def test_html_escapes_and_labels_synthetic(self):
        s = load_snapshot(json.dumps(synthetic_snapshot()))
        html = render_html(audit(s), synthetic=True)
        self.assertIn("SYNTHETIC", html)
        self.assertIn("WeightLens", html)


if __name__ == "__main__":
    unittest.main()
