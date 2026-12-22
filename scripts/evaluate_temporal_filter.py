"""Évalue le filtrage temporel One Euro sur une séquence MPII légèrement perturbée.

La séquence est synthétique : une image MPII debout est animée par de petites
transformations géométriques (translation, rotation, échelle) et du bruit
photométrique. Cela permet de mesurer la réduction du sautillement des points
et la stabilité de la classe prédite, sans prétendre à une évaluation sur
vidéos réelles.

Usage (Python 3.12) :
    python scripts/evaluate_temporal_filter.py
"""

from __future__ import annotations

import json
import sys
from pathlib import Path
from typing import Any

import cv2
import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from src.pose_mediapipe import Pose33Extractor  # noqa: E402
from src.posture_features import normalize_world_landmarks  # noqa: E402
from src.posture_model import PostureClassifier  # noqa: E402
from src.temporal_filter import FeatureSmoother, MajorityVote  # noqa: E402

BG, INK, CORAL, TEAL, MUTED, GRID = "#FAF7F0", "#132238", "#E76F51", "#147D8C", "#66706B", "#D9CEBC"


def make_jittered_sequence(image_bgr: np.ndarray, n_frames: int = 60, seed: int = 42) -> list[np.ndarray]:
    rng = np.random.default_rng(seed)
    h, w = image_bgr.shape[:2]
    frames: list[np.ndarray] = []
    for t in range(n_frames):
        angle = rng.uniform(-1.4, 1.4)
        scale = 1.0 + rng.uniform(-0.012, 0.012)
        tx, ty = rng.uniform(-2.5, 2.5), rng.uniform(-2.5, 2.5)
        matrix = cv2.getRotationMatrix2D((w / 2, h / 2), angle, scale)
        matrix[0, 2] += tx
        matrix[1, 2] += ty
        frame = cv2.warpAffine(image_bgr, matrix, (w, h), borderMode=cv2.BORDER_REFLECT)
        noise = rng.normal(0, 2.4, frame.shape).astype(np.float32)
        frame = np.clip(frame.astype(np.float32) + noise + rng.uniform(-5, 5), 0, 255).astype(np.uint8)
        frames.append(frame)
    return frames


def step_norms(features: np.ndarray) -> np.ndarray:
    diffs = np.diff(features, axis=0)
    return np.linalg.norm(diffs, axis=1) / np.sqrt(features.shape[1])


def switches(labels: list[str]) -> int:
    return sum(a != b for a, b in zip(labels[:-1], labels[1:]))


def main() -> None:
    manifest = json.loads((ROOT / "data" / "mpii" / "manifest.json").read_text(encoding="utf-8"))
    classifier = PostureClassifier(model_key="svm", models_dir=ROOT / "models")
    extractor = Pose33Extractor(static_image_mode=True, min_detection_confidence=0.5, max_width=960, max_height=720)
    chosen = None
    for entry in manifest["images"]:
        if entry["split"] != "val" or entry["label"] != "debout":
            continue
        image = cv2.imread(str(ROOT / entry["path"]))
        pose = extractor.process(image)
        if pose.detected and classifier.predict(normalize_world_landmarks(pose.world_landmarks)).label == entry["label"]:
            chosen, base_image = entry, image
            break
    if chosen is None:
        raise RuntimeError("Aucune image debout détectée dans le split de validation.")
    print("Séquence de test :", chosen["image"], "| classe :", chosen["label"])

    frames = make_jittered_sequence(base_image, n_frames=60, seed=42)
    timestamps = np.arange(len(frames)) / 20.0  # 20 images/s simulées
    smoother = FeatureSmoother(99, min_cutoff=1.0, beta=0.35)
    raw_features, smooth_features, raw_labels, smooth_labels, majority_labels = [], [], [], [], []
    vote = MajorityVote(window=7)
    for frame, timestamp in zip(frames, timestamps):
        pose = extractor.process(frame)
        if not pose.detected:
            raise RuntimeError("Perte de détection pendant la séquence de test.")
        raw = normalize_world_landmarks(pose.world_landmarks)
        smooth = smoother(raw, float(timestamp))
        pred_raw = classifier.predict(raw)
        pred_smooth = classifier.predict(smooth)
        raw_features.append(raw)
        smooth_features.append(smooth)
        raw_labels.append(pred_raw.label)
        smooth_labels.append(pred_smooth.label)
        majority_labels.append(vote.update(pred_smooth.label))
    extractor.close()
    raw_features = np.asarray(raw_features)
    smooth_features = np.asarray(smooth_features)
    raw_step = step_norms(raw_features)
    smooth_step = step_norms(smooth_features)
    raw_mean, smooth_mean = float(np.mean(raw_step)), float(np.mean(smooth_step))
    reduction = 1.0 - smooth_mean / raw_mean if raw_mean > 0 else 0.0
    result = {
        "sequence": {
            "base_image": chosen["image"], "class": chosen["label"], "frames": len(frames),
            "synthetic_perturbations": "translation ±2,5 px, rotation ±1,4°, échelle ±1,2 %, bruit σ=2,4, luminosité ±5",
            "fps": 20,
        },
        "jitter": {
            "raw_mean": round(raw_mean, 5), "raw_median": round(float(np.median(raw_step)), 5),
            "filtered_mean": round(smooth_mean, 5), "filtered_median": round(float(np.median(smooth_step)), 5),
            "reduction_pct": round(reduction * 100.0, 1),
        },
        "stability": {
            "raw_class_counts": {c: raw_labels.count(c) for c in sorted(set(raw_labels))},
            "smooth_class_counts": {c: smooth_labels.count(c) for c in sorted(set(smooth_labels))},
            "majority_class_counts": {c: majority_labels.count(c) for c in sorted(set(majority_labels))},
            "raw_switches": switches(raw_labels), "smooth_switches": switches(smooth_labels),
            "majority_switches": switches(majority_labels),
        },
        "params": {"min_cutoff": 1.0, "beta": 0.35, "d_cutoff": 1.0, "majority_window": 7},
    }
    out = ROOT / "outputs" / "posture"
    out.mkdir(parents=True, exist_ok=True)
    (out / "temporal_filter.json").write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding="utf-8")

    plt.rcParams.update({"font.family": "DejaVu Sans", "figure.facecolor": BG, "axes.facecolor": BG})
    fig, axes = plt.subplots(1, 2, figsize=(11.8, 4.0), gridspec_kw={"width_ratios": [2.1, 1.0]})
    x = np.arange(1, len(raw_step) + 1)
    axes[0].plot(x, raw_step * 100, color=CORAL, linewidth=1.1, alpha=0.7, label="Sans filtre")
    axes[0].plot(x, smooth_step * 100, color=TEAL, linewidth=2.0, label="One Euro (min_cutoff=1, β=0,35)")
    axes[0].set_xlabel("Transition entre trames")
    axes[0].set_ylabel("Saut moyen des points (×100)")
    axes[0].set_title("Sautillage des 33 points au fil des trames", loc="left", pad=14)
    axes[0].grid(True, alpha=0.5)
    axes[0].legend(loc="upper right")
    bars = axes[1].bar(["Sans\nfiltre", "One\nEuro"], [raw_mean * 100, smooth_mean * 100], color=[CORAL, TEAL], width=0.58)
    for bar, value in zip(bars, [raw_mean * 100, smooth_mean * 100]):
        axes[1].text(bar.get_x() + bar.get_width() / 2, bar.get_height() + max(raw_mean * 100, 0.01) * 0.03,
                     f"{value:.2f}", ha="center", fontsize=10, fontweight="bold", color=INK)
    axes[1].set_ylabel("Saut moyen (×100)")
    axes[1].set_title(f"Réduction : {reduction * 100:.0f} %", loc="left", pad=14, color=TEAL)
    axes[1].grid(True, axis="y", alpha=0.5)
    fig.suptitle("Effet du filtrage temporel sur une séquence MPII perturbée (60 trames)", x=0.02, ha="left",
                 fontsize=14, fontweight="bold", color=INK)
    fig.tight_layout(rect=(0, 0, 1, 0.93))
    fig.savefig(out / "temporal_filter.png", dpi=170, bbox_inches="tight", facecolor=BG)
    plt.close(fig)
    print(json.dumps({"jitter": result["jitter"], "stability": result["stability"]}, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
