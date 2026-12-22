"""Tests unitaires légers de PoseVision (exécution : python -m unittest discover -s tests)."""

from __future__ import annotations

import sys
import unittest
from pathlib import Path

import cv2
import numpy as np

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from src.angles import angle_deg, compute_posture  # noqa: E402
from src.body25 import (  # noqa: E402
    BODY25_TO_COCO17,
    MODEL_PAF_ORDER,
    PAF_PAIRS,
    PART_NAMES,
    RENDER_PAIRS,
)
from src.engine import OpenPoseBODY25, PersonPose, find_peaks  # noqa: E402
from src.evaluation import bootstrap_ci, evaluate_prediction, oks, prediction_to_coco17  # noqa: E402


class TestDefinitions(unittest.TestCase):
    def test_body25_definitions(self) -> None:
        self.assertEqual(len(PART_NAMES), 25)
        self.assertEqual(len(PAF_PAIRS), 26)
        self.assertEqual(len(RENDER_PAIRS), 24)
        self.assertEqual(sorted(MODEL_PAF_ORDER), list(range(26)))
        self.assertEqual(len(BODY25_TO_COCO17), 17)
        self.assertEqual(sorted(BODY25_TO_COCO17.values()), list(range(17)))
        self.assertTrue(all(0 <= a < 25 and 0 <= b < 25 for a, b in PAF_PAIRS))

    def test_angles(self) -> None:
        self.assertAlmostEqual(angle_deg(np.array([0, 1]), np.array([0, 0]), np.array([1, 0])), 90.0, places=4)
        self.assertAlmostEqual(angle_deg(np.array([-1, 0]), np.array([0, 0]), np.array([1, 0])), 180.0, places=4)
        self.assertTrue(np.isnan(angle_deg(np.array([0, 0]), np.array([0, 0]), np.array([0, 0]))))


class TestPeaksAndDecoding(unittest.TestCase):
    def test_gaussian_peak_is_subpixel(self) -> None:
        y, x = np.mgrid[0:40, 0:40].astype(np.float32)
        heatmap = np.exp(-((x - 20.3) ** 2 + (y - 12.6) ** 2) / (2 * 1.4**2)).astype(np.float32)
        peaks = find_peaks(heatmap, threshold=0.3)
        self.assertEqual(len(peaks), 1)
        self.assertAlmostEqual(float(peaks[0, 0]), 20.3, delta=0.25)
        self.assertAlmostEqual(float(peaks[0, 1]), 12.6, delta=0.25)

    def test_paf_integration(self) -> None:
        paf = np.zeros((2, 30, 30), dtype=np.float32)
        paf[0, :, :] = 1.0  # champ horizontal vers la droite
        score_good = OpenPoseBODY25._peak_between(paf, (5.0, 15.0), (20.0, 15.0))
        score_bad = OpenPoseBODY25._peak_between(paf, (20.0, 15.0), (5.0, 15.0))
        self.assertGreater(score_good, 0.95)
        self.assertLess(score_bad, -0.95)

    def test_engine_on_reference_image(self) -> None:
        prototxt = ROOT / "models" / "pose_deploy.prototxt"
        weights = ROOT / "models" / "pose_iter_584000.caffemodel"
        if not (prototxt.exists() and weights.exists()):
            self.skipTest("Modèle BODY_25 absent")
        engine = OpenPoseBODY25(prototxt, weights, net_height=368)
        image = cv2.imread(str(ROOT / "data" / "samples" / "opencv_pose.png"))
        result = engine.infer(image)
        self.assertEqual(result.persons[0].joint_count, 25)
        self.assertGreater(len(result.persons[0].limbs), 20)
        self.assertGreater(result.persons[0].score, 0.5)
        posture = compute_posture(result.persons[0])
        self.assertEqual(len(posture["angles"]), 6)
        self.assertIsNotNone(posture["trunk_tilt"])
        self.assertIn("disclaimer", posture)


class TestMetrics(unittest.TestCase):
    def setUp(self) -> None:
        self.kp = np.full((25, 3), [100.0, 200.0, 0.9], dtype=np.float32)
        self.kp[:, 0] += np.arange(25) * 3
        self.kp[:, 1] += np.arange(25) * 2
        self.person = PersonPose(keypoints=self.kp, score=0.9)
        self.gt = prediction_to_coco17(self.person).astype(float)
        self.bbox = [50.0, 100.0, 200.0, 300.0]

    def test_perfect_prediction(self) -> None:
        self.assertAlmostEqual(oks(self.gt, self.gt, self.bbox), 1.0, places=5)
        metrics = evaluate_prediction(self.person, self.gt, self.bbox)
        self.assertAlmostEqual(metrics["pck_10"], 1.0, places=5)
        self.assertAlmostEqual(metrics["oks"], 1.0, places=5)
        self.assertEqual(metrics["joints_predicted"], 17)

    def test_missing_prediction_is_penalized(self) -> None:
        metrics = evaluate_prediction(None, self.gt, self.bbox)
        self.assertEqual(metrics["oks"], 0.0)
        self.assertEqual(metrics["pck_10"], 0.0)
        self.assertEqual(metrics["joints_predicted"], 0)

    def test_masked_gt_is_ignored(self) -> None:
        gt = self.gt.copy()
        gt[:, 2] = 0.0
        gt[0, 2] = 2.0
        self.assertAlmostEqual(oks(gt, gt, self.bbox), 1.0, places=5)

    def test_bootstrap_interval(self) -> None:
        low, high = bootstrap_ci([0.5, 0.6, 0.7, 0.8, 0.9], n_bootstrap=500, seed=1)
        self.assertLessEqual(low, 0.7)
        self.assertGreaterEqual(high, 0.7)
        self.assertLess(low, high)


if __name__ == "__main__":
    unittest.main()
