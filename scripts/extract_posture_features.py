"""Extrait les 33 points 3D MediaPipe Pose des images MPII et construit les features.

Usage (Python 3.12 + mediapipe) :
    python scripts/extract_posture_features.py

Sorties :
    data/mpii/processed/landmarks_33.csv    coordonnées brutes image + monde
    data/mpii/processed/features.csv        features géométriques normalisées (99 dimensions)
    outputs/posture/extraction_summary.json
"""

from __future__ import annotations

import csv
import json
import statistics
import sys
import time
from pathlib import Path
from typing import Any

import cv2
import numpy as np

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from src.pose_mediapipe import LANDMARK_NAMES, Pose33Extractor  # noqa: E402
from src.posture_features import FEATURE_VERSION, normalize_world_landmarks, normalized_feature_names  # noqa: E402

MANIFEST = ROOT / "data" / "mpii" / "manifest.json"
PROCESSED = ROOT / "data" / "mpii" / "processed"


def landmark_columns(prefix: str) -> list[str]:
    columns: list[str] = []
    for idx in range(33):
        for field in ("x", "y", "z", "visibility", "presence"):
            columns.append(f"{prefix}_{idx:02d}_{field}")
    return columns


def main() -> None:
    manifest = json.loads(MANIFEST.read_text(encoding="utf-8"))
    PROCESSED.mkdir(parents=True, exist_ok=True)
    (ROOT / "outputs" / "posture").mkdir(parents=True, exist_ok=True)
    extractor = Pose33Extractor(
        static_image_mode=True,
        model_complexity=1,
        min_detection_confidence=0.5,
        max_width=960,
        max_height=720,
    )
    raw_fields = [
        "image", "label", "split", "video_id", "activity", "detected", "latency_ms", "mean_visibility",
    ] + landmark_columns("img") + landmark_columns("world")
    feature_fields = ["image", "label", "split", "video_id", "activity", "mean_visibility"] + normalized_feature_names()
    raw_rows: list[dict[str, Any]] = []
    feature_rows: list[dict[str, Any]] = []
    detection = {"train": {}, "val": {}}
    latencies: list[float] = []
    failures: list[dict[str, str]] = []

    items = manifest["images"]
    for order, entry in enumerate(items, start=1):
        image = cv2.imread(str(ROOT / entry["path"]))
        if image is None:
            failures.append({"image": entry["image"], "reason": "lecture impossible"})
            continue
        result = extractor.process(image)
        base = {
            "image": entry["image"],
            "label": entry["label"],
            "split": entry["split"],
            "video_id": entry["video_id"],
            "activity": entry["activity"],
        }
        latencies.append(result.latency_ms)
        row: dict[str, Any] = {**base, "detected": int(result.detected), "latency_ms": round(result.latency_ms, 3),
                               "mean_visibility": round(result.mean_visibility, 4)}
        if result.detected:
            img_flat = result.image_landmarks.reshape(-1)
            world_flat = result.world_landmarks.reshape(-1)
            for name, value in zip(landmark_columns("img"), img_flat):
                row[name] = round(float(value), 6)
            for name, value in zip(landmark_columns("world"), world_flat):
                row[name] = round(float(value), 6)
            try:
                feature = normalize_world_landmarks(result.world_landmarks)
                feature_rows.append({**base, "mean_visibility": round(result.mean_visibility, 4),
                                     **{name: round(float(v), 6) for name, v in zip(normalized_feature_names(), feature)}})
            except ValueError as exc:
                failures.append({"image": entry["image"], "reason": str(exc)})
        else:
            failures.append({"image": entry["image"], "reason": "aucune pose MediaPipe"})
            for name in landmark_columns("img") + landmark_columns("world"):
                row[name] = ""
        raw_rows.append(row)
        detection[entry["split"]].setdefault(entry["label"], [0, 0])
        detection[entry["split"]][entry["label"]][1] += 1
        if result.detected:
            detection[entry["split"]][entry["label"]][0] += 1
        if order % 25 == 0 or order == len(items):
            print(f"[{order:3d}/{len(items)}] {entry['image']} | {entry['label']} | détecté={result.detected} | {result.latency_ms:.1f} ms")
    extractor.close()

    with (PROCESSED / "landmarks_33.csv").open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=raw_fields)
        writer.writeheader()
        writer.writerows(raw_rows)
    with (PROCESSED / "features.csv").open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=feature_fields)
        writer.writeheader()
        writer.writerows(feature_rows)

    summary = {
        "date": time.strftime("%Y-%m-%d %H:%M:%S"),
        "framework": "MediaPipe Pose (BlazePose) — solutions.pose.Pose",
        "model_complexity": 1,
        "static_image_mode": True,
        "resolution_max": [960, 720],
        "landmark_count": 33,
        "feature_version": FEATURE_VERSION,
        "feature_dimension": 99,
        "images_manifest": len(items),
        "images_processed": len(raw_rows),
        "detected": len(feature_rows),
        "detection_rate": round(len(feature_rows) / max(len(raw_rows), 1), 4),
        "detection_by_split_class": {
            split: {label: {"detected": vals[0], "total": vals[1]} for label, vals in labels.items()}
            for split, labels in detection.items()
        },
        "latency_ms": {
            "moyenne": round(float(np.mean(latencies)), 2),
            "mediane": round(float(statistics.median(latencies)), 2),
            "p95": round(float(np.percentile(latencies, 95)), 2),
        },
        "failures": failures[:30],
        "feature_definition": "33 points monde × (x, y, z), centrés sur le bassin, divisés par la longueur du tronc.",
        "note": "L’ordre des 33 points suit MediaPipe Pose ; voir src/pose_mediapipe.py.",
    }
    (ROOT / "outputs" / "posture" / "extraction_summary.json").write_text(
        json.dumps(summary, ensure_ascii=False, indent=2), encoding="utf-8"
    )
    print("Résumé :", {k: summary[k] for k in ("detected", "images_processed", "detection_rate", "latency_ms")})


if __name__ == "__main__":
    main()
