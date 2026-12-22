"""Tests du sujet 9 : features 33 points, lissage temporel et classifieur de posture."""

from __future__ import annotations

import importlib.util
import sys
import unittest
from pathlib import Path

import cv2
import numpy as np

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from src.posture_features import engineered_geometry, normalize_world_landmarks, normalized_feature_names  # noqa: E402
from src.temporal_filter import FeatureSmoother, MajorityVote, OneEuroFilter  # noqa: E402


class TestPostureFeatures(unittest.TestCase):
    def test_normalization_is_translation_and_scale_invariant(self) -> None:
        rng = np.random.default_rng(7)
        points = rng.normal(0, 0.3, size=(33, 3))
        points[:, 1] += 0.4
        points[23] = [0.08, 0.02, 0.0]
        points[24] = [-0.08, 0.02, 0.0]
        points[11] = [0.20, 0.55, 0.0]
        points[12] = [-0.20, 0.55, 0.0]
        base = normalize_world_landmarks(points)
        self.assertEqual(base.shape, (99,))
        self.assertEqual(len(normalized_feature_names()), 99)
        transformed = normalize_world_landmarks(points * 2.5 + np.array([3.0, -1.2, 0.7]))
        np.testing.assert_allclose(base, transformed, atol=1e-5)

    def test_engineered_geometry_on_raised_arms(self) -> None:
        points = np.zeros((33, 3), dtype=float)
        points[11] = [0.3, -0.5, 0]
        points[12] = [-0.3, -0.5, 0]
        points[23] = [0.14, 0.2, 0]
        points[24] = [-0.14, 0.2, 0]
        points[13] = [0.55, -0.65, 0]
        points[14] = [-0.55, -0.65, 0]
        points[15] = [0.45, -1.0, 0]
        points[16] = [-0.45, -1.0, 0]
        points[0] = [0.0, -0.85, 0]
        geo = engineered_geometry(points.reshape(-1))
        self.assertEqual(geo["wrists_above_shoulders"], 1.0)
        self.assertEqual(geo["wrists_above_head"], 1.0)
        self.assertGreater(geo["elbow_left_deg"], 10)

    def test_invalid_shape_raises(self) -> None:
        with self.assertRaises(ValueError):
            normalize_world_landmarks(np.zeros((16, 3)))


class TestTemporalFilter(unittest.TestCase):
    def test_one_euro_reduces_jitter(self) -> None:
        rng = np.random.default_rng(42)
        t = np.arange(80) / 20.0
        raw = 0.5 + 0.12 * np.sin(2 * np.pi * 0.25 * t) + rng.normal(0, 0.05, len(t))
        smoother = FeatureSmoother(1, min_cutoff=1.0, beta=0.35)
        filtered = np.array([smoother([v], float(ti))[0] for v, ti in zip(raw, t)])
        np.testing.assert_allclose(filtered[:5], raw[:5], atol=0.08)
        self.assertLess(np.std(np.diff(filtered)), np.std(np.diff(raw)))
        self.assertLess(np.var(filtered[5:] - raw[5:]), np.var(raw))

    def test_scalar_filter_tracks_step(self) -> None:
        filt = OneEuroFilter(min_cutoff=2.0, beta=0.5)
        outputs = [filt(float(x), i / 30.0) for i, x in enumerate([0.0] * 10 + [1.0] * 20)]
        self.assertGreater(outputs[-1], 0.9)

    def test_majority_vote(self) -> None:
        vote = MajorityVote(window=5)
        for label in ["debout", "debout", "assis", "debout", "assis", "debout"]:
            result = vote.update(label)
        self.assertEqual(result, "debout")
        self.assertGreater(vote.stability, 0.5)


class TestMediaPipePipeline(unittest.TestCase):
    def test_mediapipe_and_classifier(self) -> None:
        if importlib.util.find_spec("mediapipe") is None:
            self.skipTest("MediaPipe non installé dans cet interpréteur (utiliser Python 3.12).")
        if not (ROOT / "models" / "posture_svm.joblib").exists():
            self.skipTest("Modèle de posture non entraîné.")
        from src.pose_mediapipe import Pose33Extractor
        from src.posture_features import normalize_world_landmarks
        from src.posture_model import PostureClassifier

        image = cv2.imread(str(ROOT / "data" / "mpii" / "images" / "054802150.jpg"))
        self.assertIsNotNone(image)
        with Pose33Extractor(static_image_mode=True) as extractor:
            pose = extractor.process(image)
        self.assertTrue(pose.detected)
        self.assertEqual(pose.image_landmarks.shape, (33, 5))
        self.assertEqual(pose.world_landmarks.shape, (33, 5))
        feature = normalize_world_landmarks(pose.world_landmarks)
        self.assertEqual(feature.shape, (99,))
        prediction = PostureClassifier("svm", ROOT / "models").predict(feature)
        self.assertIn(prediction.label, {"debout", "assis", "bras_leves"})
        self.assertGreaterEqual(prediction.confidence, 0.0)
        self.assertLessEqual(prediction.confidence, 1.0)
        self.assertAlmostEqual(sum(prediction.probabilities.values()), 1.0, places=4)


if __name__ == "__main__":
    unittest.main()
