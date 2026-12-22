"""Traitement par lot d'un dossier d'images avec sorties JSONL et CSV.

Exemple :
    python -m src.batch --input data/samples/gallery --output outputs/batch_demo \
        --annotated-dir outputs/examples/batch
"""

from __future__ import annotations

import argparse
import csv
import json
import sys
import time
from pathlib import Path
from typing import Any

import cv2

from .angles import compute_posture
from .drawing import draw_pose
from .engine import OpenPoseBODY25

IMAGE_EXTENSIONS = {".jpg", ".jpeg", ".png", ".bmp", ".webp"}


def process_folder(
    input_dir: str | Path,
    output_prefix: str | Path,
    net_height: int = 368,
    annotated_dir: str | Path | None = None,
    max_images: int | None = None,
) -> dict[str, Any]:
    """Infère toutes les images d'un dossier et écrit les résultats structurés."""
    input_dir = Path(input_dir)
    files = sorted(p for p in input_dir.rglob("*") if p.suffix.lower() in IMAGE_EXTENSIONS)
    if max_images is not None:
        files = files[:max_images]
    if not files:
        raise FileNotFoundError(f"Aucune image dans {input_dir}")
    output_prefix = Path(output_prefix)
    output_prefix.parent.mkdir(parents=True, exist_ok=True)
    annotated_dir = Path(annotated_dir) if annotated_dir else None
    if annotated_dir:
        annotated_dir.mkdir(parents=True, exist_ok=True)
    engine = OpenPoseBODY25(net_height=net_height)
    rows: list[dict[str, Any]] = []
    jsonl_records: list[dict[str, Any]] = []
    for index, file in enumerate(files, start=1):
        image = cv2.imread(str(file))
        if image is None:
            print(f"[ignorée] {file} : lecture impossible", file=sys.stderr)
            continue
        started = time.perf_counter()
        result = engine.infer(image, net_height=net_height)
        elapsed_ms = (time.perf_counter() - started) * 1000.0
        best = result.best_person()
        record = {
            "source": str(file).replace("\\", "/"),
            "image_size": list(result.image_size),
            "net_input_size": list(result.input_size),
            "inference_ms": round(elapsed_ms, 2),
            "person_count": len(result.persons),
            "persons": [
                {**person.to_dict(), "posture": compute_posture(person) if person is best else None}
                for person in result.persons
            ],
        }
        jsonl_records.append(record)
        rows.append(
            {
                "image": file.name,
                "largeur": result.image_size[0],
                "hauteur": result.image_size[1],
                "personnes_detectees": len(result.persons),
                "points_personne_principale": best.joint_count if best else 0,
                "confiance_moyenne": round(best.score, 4) if best else 0.0,
                "inclinaison_tronc_deg": (
                    compute_posture(best).get("trunk_tilt", {}).get("value_deg") if best else None
                ),
                "latence_ms": round(elapsed_ms, 2),
            }
        )
        if annotated_dir:
            cv2.imwrite(
                str(annotated_dir / f"{index:03d}_{file.stem}.jpg"),
                draw_pose(image, result),
                [cv2.IMWRITE_JPEG_QUALITY, 92],
            )
        print(f"[{index}/{len(files)}] {file.name} : {len(result.persons)} personne(s), {elapsed_ms:.0f} ms")
    jsonl_path = output_prefix.with_suffix(".jsonl")
    csv_path = output_prefix.with_suffix(".csv")
    jsonl_path.write_text(
        "\n".join(json.dumps(r, ensure_ascii=False) for r in jsonl_records) + "\n",
        encoding="utf-8",
    )
    with csv_path.open("w", newline="", encoding="utf-8-sig") as handle:
        writer = csv.DictWriter(handle, fieldnames=list(rows[0].keys()))
        writer.writeheader()
        writer.writerows(rows)
    summary = {
        "images_traitees": len(jsonl_records),
        "personnes_detectees": sum(r["person_count"] for r in jsonl_records),
        "latence_moyenne_ms": round(
            sum(r["inference_ms"] for r in jsonl_records) / max(len(jsonl_records), 1), 2
        ),
    }
    output_prefix.with_name(output_prefix.name + "_summary.json").write_text(
        json.dumps(summary, ensure_ascii=False, indent=2), encoding="utf-8"
    )
    return summary


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--input", required=True, help="Dossier d'images en entrée.")
    parser.add_argument("--output", default="outputs/batch/resultats", help="Préfixe des sorties.")
    parser.add_argument("--height", type=int, default=368, help="Hauteur d'entrée du réseau.")
    parser.add_argument("--annotated-dir", default=None, help="Dossier des images annotées.")
    parser.add_argument("--max-images", type=int, default=None)
    args = parser.parse_args()
    summary = process_folder(
        args.input, args.output, args.height, args.annotated_dir, args.max_images
    )
    print(json.dumps(summary, ensure_ascii=False))


if __name__ == "__main__":
    main()
