"""Génère les sorties de démonstration : galerie multi-personnes et carte PAF.

Usage :
    python scripts/build_gallery.py
"""

from __future__ import annotations

import json
import sys
import time
from pathlib import Path

import cv2

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from src.drawing import draw_pose, make_heatmap_figure  # noqa: E402
from src.engine import OpenPoseBODY25  # noqa: E402


def main() -> None:
    output_dir = ROOT / "outputs" / "examples" / "gallery"
    figures_dir = ROOT / "outputs" / "figures"
    output_dir.mkdir(parents=True, exist_ok=True)
    figures_dir.mkdir(parents=True, exist_ok=True)
    manifest = json.loads((ROOT / "data" / "samples" / "manifest.json").read_text(encoding="utf-8"))
    engine = OpenPoseBODY25()
    summaries = []

    # Sortie de l'image de référence à personne unique.
    demo_path = ROOT / "data" / "samples" / "opencv_pose.png"
    demo = cv2.imread(str(demo_path))
    result = engine.infer(demo, keep_maps=True)
    cv2.imwrite(
        str(ROOT / "outputs" / "examples" / "opencv_pose_annote.jpg"),
        draw_pose(demo, result),
        [cv2.IMWRITE_JPEG_QUALITY, 94],
    )
    cv2.imwrite(
        str(figures_dir / "heatmaps_paf.png"),
        cv2.cvtColor(make_heatmap_figure(result.raw.heatmaps, result.raw.pafs), cv2.COLOR_RGB2BGR),
    )
    summaries.append(
        {
            "image": demo_path.name,
            "personnes": len(result.persons),
            "points": [p.joint_count for p in result.persons],
            "confiance": [round(p.score, 3) for p in result.persons],
            "inference_ms": round(result.elapsed_ms, 1),
        }
    )
    print(f"[référence] {len(result.persons)} personne(s), {result.elapsed_ms:.0f} ms")

    for entry in manifest["images"]:
        path = ROOT / "data" / "samples" / "gallery" / entry["file_name"]
        image = cv2.imread(str(path))
        if image is None:
            print(f"[ignorée] {path}")
            continue
        started = time.perf_counter()
        result = engine.infer(image)
        overlay = draw_pose(image, result)
        destination = output_dir / f"{path.stem}_pose.jpg"
        cv2.imwrite(str(destination), overlay, [cv2.IMWRITE_JPEG_QUALITY, 92])
        row = {
            "image": entry["file_name"],
            "personnes_annotees": entry["annotated_persons"],
            "personnes_detectees": len(result.persons),
            "points_par_personne": [p.joint_count for p in result.persons],
            "confiance_moyenne": [round(p.score, 3) for p in result.persons],
            "inference_ms": round((time.perf_counter() - started) * 1000, 1),
        }
        summaries.append(row)
        print(f"[galerie] {entry['file_name']} : {len(result.persons)} personne(s) détectée(s)")

    (output_dir / "summary.json").write_text(
        json.dumps(summaries, ensure_ascii=False, indent=2), encoding="utf-8"
    )


if __name__ == "__main__":
    main()
