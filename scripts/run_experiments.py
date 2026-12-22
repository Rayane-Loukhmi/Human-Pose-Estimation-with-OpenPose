"""Exécute l'évaluation COCO, l'étude de résolution et le benchmark de latence.

Usage :
    python scripts/run_experiments.py

Sorties dans outputs/metrics/ :
    predictions.json, metrics.json, metrics_per_image.csv,
    metrics_per_keypoint.csv, resolution_results.csv, latency_benchmark.json
"""

from __future__ import annotations

import argparse
import csv
import json
import os
import platform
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

from src.drawing import draw_pose  # noqa: E402
from src.engine import OpenPoseBODY25, PersonPose  # noqa: E402
from src.evaluation import (  # noqa: E402
    aggregate_metrics,
    evaluate_prediction,
    oks,
    prediction_to_coco17,
)


def write_csv(path: Path, rows: list[dict[str, Any]], fieldnames: list[str] | None = None) -> None:
    if not rows:
        return
    path.parent.mkdir(parents=True, exist_ok=True)
    names = fieldnames or list(rows[0].keys())
    with path.open("w", newline="", encoding="utf-8-sig") as handle:
        writer = csv.DictWriter(handle, fieldnames=names, extrasaction="ignore")
        writer.writeheader()
        writer.writerows(rows)


def best_match(persons: list[PersonPose], gt: np.ndarray, bbox: list[float]) -> tuple[int | None, PersonPose | None]:
    if not persons:
        return None, None
    scores = [oks(prediction_to_coco17(p), gt, bbox) for p in persons]
    index = int(np.argmax(scores))
    return index, persons[index]


def evaluate_images(
    engine: OpenPoseBODY25,
    images: list[dict[str, Any]],
    net_height: int,
    keep_overlays: bool = False,
) -> list[dict[str, Any]]:
    records: list[dict[str, Any]] = []
    overlay_dir = ROOT / "outputs" / "examples" / "eval"
    if keep_overlays:
        overlay_dir.mkdir(parents=True, exist_ok=True)
    for order, entry in enumerate(images, start=1):
        image = cv2.imread(str(ROOT / entry["path"]))
        if image is None:
            raise FileNotFoundError(entry["path"])
        t0 = time.perf_counter()
        result = engine.infer(
            image,
            net_height=net_height,
            heatmap_threshold=0.1,
            paf_threshold=0.05,
            max_people=16,
            min_joints=3,
        )
        total_ms = (time.perf_counter() - t0) * 1000.0
        gt = np.asarray(entry["gt"]["keypoints_coco17"], dtype=float)
        bbox = entry["gt"]["bbox_xywh"]
        idx, person = best_match(result.persons, gt, bbox)
        metrics = evaluate_prediction(person, gt, bbox)
        metrics.update(
            {
                "id": entry["id"],
                "file_name": entry["file_name"],
                "stratum": entry["stratum"],
                "surface_relative": round(
                    bbox[2] * bbox[3] / float(entry["width"] * entry["height"]), 4
                ),
                "surface_px": int(bbox[2] * bbox[3]),
                "diagonale_px": round(float(np.hypot(bbox[2], bbox[3])), 1),
                "gt_valid": [bool(v > 0) for v in gt[:, 2]],
                "predicted_persons": len(result.persons),
                "matched_person_index": idx,
                "matched_mean_confidence": round(float(person.score), 4) if person else 0.0,
                "input_width": result.input_size[0],
                "input_height": result.input_size[1],
                "forward_ms": round(float(result.elapsed_ms), 2),
                "total_ms": round(float(total_ms), 2),
            }
        )
        records.append(metrics)
        if keep_overlays:
            overlay = draw_pose(image, result)
            cv2.imwrite(
                str(overlay_dir / f"{order:02d}_{Path(entry['file_name']).stem}.jpg"),
                overlay,
                [cv2.IMWRITE_JPEG_QUALITY, 92],
            )
        print(
            f"[{order:02d}/{len(images)}] {entry['file_name']} | "
            f"OKS={metrics['oks']:.3f} PCK@0,1={metrics['pck_10']:.3f} | "
            f"{total_ms:.0f} ms | {len(result.persons)} personne(s)"
        )
    return records


def resolution_study(
    engine: OpenPoseBODY25,
    images: list[dict[str, Any]],
    heights: list[int],
) -> list[dict[str, Any]]:
    records: list[dict[str, Any]] = []
    for height in heights:
        # Une inférence à vide pour stabiliser les caches et le gestionnaire de threads.
        warm = cv2.imread(str(ROOT / images[0]["path"]))
        engine.infer(warm, net_height=height)
        results: list[dict[str, Any]] = []
        for entry in images:
            image = cv2.imread(str(ROOT / entry["path"]))
            t0 = time.perf_counter()
            result = engine.infer(image, net_height=height)
            total_ms = (time.perf_counter() - t0) * 1000.0
            gt = np.asarray(entry["gt"]["keypoints_coco17"], dtype=float)
            bbox = entry["gt"]["bbox_xywh"]
            _, person = best_match(result.persons, gt, bbox)
            metrics = evaluate_prediction(person, gt, bbox)
            results.append(
                {
                    "oks": metrics["oks"],
                    "pck_10": metrics["pck_10"],
                    "pck_20": metrics["pck_20"],
                    "forward_ms": result.elapsed_ms,
                    "total_ms": total_ms,
                }
            )
        row = {
            "resolution": int(height),
            "n_images": len(results),
            "oks_moyen": round(float(np.mean([r["oks"] for r in results])), 4),
            "pck_10": round(float(np.mean([r["pck_10"] for r in results])), 4),
            "pck_20": round(float(np.mean([r["pck_20"] for r in results])), 4),
            "latence_forward_mediane_ms": round(float(statistics.median(r["forward_ms"] for r in results)), 2),
            "latence_totale_mediane_ms": round(float(statistics.median(r["total_ms"] for r in results)), 2),
        }
        records.append(row)
        print(
            f"[résolution {height}] OKS={row['oks_moyen']:.3f} "
            f"PCK@0,1={row['pck_10']:.3f} latence={row['latence_totale_mediane_ms']:.0f} ms"
        )
    return records


def latency_benchmark(engine: OpenPoseBODY25, image_path: str, repeats: int = 18) -> dict[str, Any]:
    image = cv2.imread(str(ROOT / image_path))
    for _ in range(3):
        engine.infer(image, net_height=368)
    forward_ms, total_ms = [], []
    for _ in range(repeats):
        t0 = time.perf_counter()
        result = engine.infer(image, net_height=368)
        total_ms.append((time.perf_counter() - t0) * 1000.0)
        forward_ms.append(float(result.elapsed_ms))
    return {
        "repetitions": repeats,
        "resolution": 368,
        "forward_ms_moyenne": round(float(np.mean(forward_ms)), 2),
        "forward_ms_mediane": round(float(np.median(forward_ms)), 2),
        "forward_ms_ecart_type": round(float(np.std(forward_ms, ddof=1)), 2),
        "forward_ms_p95": round(float(np.percentile(forward_ms, 95)), 2),
        "total_ms_moyenne": round(float(np.mean(total_ms)), 2),
        "total_ms_mediane": round(float(np.median(total_ms)), 2),
        "total_ms_p95": round(float(np.percentile(total_ms, 95)), 2),
        "images_par_seconde": round(1000.0 / float(np.median(total_ms)), 2),
    }


def environment_info() -> dict[str, Any]:
    build = cv2.getBuildInformation()
    cpu_features = ""
    for line in build.splitlines():
        if "CPU/HW features" in line or "CPU baseline" in line or "Parallel framework" in line:
            cpu_features += line.strip() + " | "
    return {
        "python": platform.python_version(),
        "os": platform.platform(),
        "processeur": platform.processor(),
        "coeurs_logiques": os.cpu_count(),
        "opencv": cv2.__version__,
        "numpy": np.__version__,
        "backend": "OpenCV DNN — CPU (DNN_TARGET_CPU)",
        "openmp_information": cpu_features.strip(" |"),
        "date": time.strftime("%Y-%m-%d %H:%M:%S"),
    }


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--net-height", type=int, default=368)
    parser.add_argument("--no-resolution", action="store_true")
    parser.add_argument("--latency-repeats", type=int, default=18)
    parser.add_argument("--no-overlays", action="store_true")
    args = parser.parse_args()

    metrics_dir = ROOT / "outputs" / "metrics"
    metrics_dir.mkdir(parents=True, exist_ok=True)
    manifest = json.loads((ROOT / "data" / "eval" / "manifest.json").read_text(encoding="utf-8"))
    images: list[dict[str, Any]] = manifest["images"]
    engine = OpenPoseBODY25()

    records = evaluate_images(engine, images, args.net_height, keep_overlays=not args.no_overlays)
    aggregate = aggregate_metrics(records)
    (metrics_dir / "metrics.json").write_text(
        json.dumps({"config": vars(args), "agregat": aggregate}, ensure_ascii=False, indent=2),
        encoding="utf-8",
    )
    write_csv(metrics_dir / "metrics_per_image.csv", records)
    write_csv(metrics_dir / "metrics_per_keypoint.csv", aggregate["par_point"])
    (metrics_dir / "predictions.json").write_text(
        json.dumps(records, ensure_ascii=False, indent=2), encoding="utf-8"
    )
    print(
        "Agrégat :",
        {k: aggregate[k] for k in ("n_images", "oks_moyen", "pck_10", "pck_20", "taux_ok", "ic95_pck_10")},
    )

    if not args.no_resolution:
        n = len(images)
        subset_idx = sorted({round(i * (n - 1) / 7) for i in range(8)})
        subset = [images[i] for i in subset_idx]
        heights = [256, 320, 368, 416, 480, 512]
        resolution_rows = resolution_study(engine, subset, heights)
        write_csv(metrics_dir / "resolution_results.csv", resolution_rows)
        print("Sous-ensemble résolution :", [entry["file_name"] for entry in subset])

    if args.latency_repeats > 0:
        benchmark = latency_benchmark(engine, "data/samples/opencv_pose.png", args.latency_repeats)
        (metrics_dir / "latency_benchmark.json").write_text(
            json.dumps(benchmark, ensure_ascii=False, indent=2), encoding="utf-8"
        )
        print("Latence :", benchmark)

    (metrics_dir / "environment.json").write_text(
        json.dumps(environment_info(), ensure_ascii=False, indent=2), encoding="utf-8"
    )


if __name__ == "__main__":
    main()
