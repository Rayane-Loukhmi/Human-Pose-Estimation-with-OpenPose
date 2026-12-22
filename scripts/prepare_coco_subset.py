"""Sélectionne et télécharge un sous-ensemble reproductible de COCO val2017.

Usage :
    python scripts/prepare_coco_subset.py

Le script suppose que `data/annotations/person_keypoints_val2017.json` est
présent. Il télécharge uniquement les images retenues, jamais le dataset
complet, puis écrit `data/eval/manifest.json` et `data/samples/manifest.json`.
"""

from __future__ import annotations

import argparse
import collections
import hashlib
import json
import time
from pathlib import Path
from typing import Any

import requests

ROOT = Path(__file__).resolve().parents[1]
ANNOTATION = ROOT / "data" / "annotations" / "person_keypoints_val2017.json"
EVAL_DIR = ROOT / "data" / "eval" / "images"
GALLERY_DIR = ROOT / "data" / "samples" / "gallery"
BASE_URL = "http://images.cocodataset.org/val2017"

STRATA: tuple[tuple[str, float, float, int], ...] = (
    ("grande", 0.30, 1.01, 8),
    ("moyenne", 0.12, 0.30, 8),
    ("petite", 0.04, 0.12, 8),
)

# Trois images multi-personnes choisies après inspection visuelle. Les identifiants
# sont figés pour que le téléchargement soit strictement reproductible.
GALLERY_IDS: tuple[int, ...] = (512929, 402720, 548339)


def stable_hash(value: str) -> str:
    return hashlib.sha256(value.encode("utf-8")).hexdigest()


def download(url: str, destination: Path, retries: int = 4) -> None:
    if destination.exists() and destination.stat().st_size > 1000:
        return
    destination.parent.mkdir(parents=True, exist_ok=True)
    last_error: Exception | None = None
    for attempt in range(retries):
        try:
            with requests.get(url, stream=True, timeout=45) as response:
                response.raise_for_status()
                with destination.open("wb") as handle:
                    for chunk in response.iter_content(chunk_size=1 << 16):
                        if chunk:
                            handle.write(chunk)
            return
        except Exception as exc:  # pragma: no cover - dépend du réseau
            last_error = exc
            time.sleep(1.5 * (attempt + 1))
    raise RuntimeError(f"Téléchargement impossible : {url} ({last_error})")


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--gallery-candidates", type=int, default=0,
                        help="Télécharge N candidats multi-personnes dans gallery_candidates/.")
    args = parser.parse_args()
    if not ANNOTATION.exists():
        raise FileNotFoundError(
            f"Annotation absente : {ANNOTATION}. Téléchargez et extrayez "
            "annotations_trainval2017.zip (lien dans data/README.md)."
        )
    data = json.loads(ANNOTATION.read_text(encoding="utf-8"))
    images: dict[int, dict[str, Any]] = {im["id"]: im for im in data["images"]}
    annotations: dict[int, list[dict[str, Any]]] = collections.defaultdict(list)
    for ann in data["annotations"]:
        annotations[int(ann["image_id"])].append(ann)

    selected: list[dict[str, Any]] = []
    for stratum, low, high, count in STRATA:
        candidates: list[tuple[str, dict[str, Any]]] = []
        for image_id, image in images.items():
            anns = [a for a in annotations[image_id] if not a.get("iscrowd", 0)]
            if len(anns) != 1:
                continue
            ann = anns[0]
            w, h = image["width"], image["height"]
            if min(w, h) < 480 or ann["num_keypoints"] < 12:
                continue
            bw, bh = ann["bbox"][2], ann["bbox"][3]
            frac = (bw * bh) / float(w * h)
            if not (low <= frac < high):
                continue
            candidates.append((stable_hash(f"posevision-eval-{image_id}"), image))
        candidates.sort(key=lambda item: item[0])
        for _, image in candidates[:count]:
            ann = [a for a in annotations[image["id"]] if not a.get("iscrowd", 0)][0]
            kps = ann["keypoints"]
            selected.append(
                {
                    "id": image["id"],
                    "file_name": image["file_name"],
                    "split": "eval",
                    "stratum": stratum,
                    "width": image["width"],
                    "height": image["height"],
                    "coco_url": image["coco_url"],
                    "flickr_url": image.get("flickr_url"),
                    "gt": {
                        "bbox_xywh": ann["bbox"],
                        "area": ann["area"],
                        "num_keypoints": ann["num_keypoints"],
                        "iscrowd": ann.get("iscrowd", 0),
                        "keypoints_coco17": [
                            [float(kps[i]), float(kps[i + 1]), int(kps[i + 2])]
                            for i in range(0, len(kps), 3)
                        ],
                    },
                }
            )

    selected.sort(key=lambda item: (item["stratum"], stable_hash(f"order-{item['id']}")))
    EVAL_DIR.mkdir(parents=True, exist_ok=True)
    for item in selected:
        item["path"] = f"data/eval/images/{item['file_name']}"
        download(
            f"{BASE_URL}/{item['file_name']}",
            ROOT / "data" / "eval" / "images" / item["file_name"],
        )
        print(f"[eval] {item['stratum']:8s} {item['file_name']} ({item['width']}x{item['height']})")
    manifest = {
        "name": "PoseVision — échantillon d'évaluation COCO val2017",
        "source": "COCO val2017 — person_keypoints_val2017.json",
        "split": "validation 2017",
        "protocol": (
            "Images contenant exactement une annotation personne non-crowd, "
            "au moins 12 points annotés et une petite dimension >= 480 px. "
            "Huit images par strate de surface relative de la boîte englobante."
        ),
        "selection": "Hachage SHA-256 déterministe, sans sélection manuelle.",
        "strata": [{"nom": n, "min": lo, "max": hi, "n": c} for n, lo, hi, c in STRATA],
        "images": selected,
    }
    (ROOT / "data" / "eval").mkdir(parents=True, exist_ok=True)
    (ROOT / "data" / "eval" / "manifest.json").write_text(
        json.dumps(manifest, ensure_ascii=False, indent=2), encoding="utf-8"
    )
    print(f"Échantillon d'évaluation : {len(selected)} images -> data/eval/manifest.json")

    if args.gallery_candidates:
        candidates = []
        for image_id, image in images.items():
            anns = [a for a in annotations[image_id] if not a.get("iscrowd", 0)]
            good = [a for a in anns if a["num_keypoints"] >= 8]
            if len(anns) >= 3 and len(good) >= 3 and min(image["width"], image["height"]) >= 640:
                candidates.append((stable_hash(f"posevision-gallery-{image_id}"), image))
        candidates.sort(key=lambda item: item[0])
        for _, image in candidates[: args.gallery_candidates]:
            download(
                f"{BASE_URL}/{image['file_name']}",
                ROOT / "data" / "samples" / "gallery_candidates" / image["file_name"],
            )
            print(f"[galerie candidate] {image['file_name']}")


def prepare_gallery() -> None:
    """Télécharge les images de galerie définitives et met à jour le manifeste."""
    if not GALLERY_IDS:
        print("Aucune image de galerie définitive : renseigner GALLERY_IDS.")
        return
    data = json.loads(ANNOTATION.read_text(encoding="utf-8"))
    images: dict[int, dict[str, Any]] = {int(im["id"]): im for im in data["images"]}
    annotations: dict[int, list[dict[str, Any]]] = collections.defaultdict(list)
    for ann in data["annotations"]:
        annotations[int(ann["image_id"])].append(ann)
    GALLERY_DIR.mkdir(parents=True, exist_ok=True)
    entries: list[dict[str, Any]] = []
    for image_id in GALLERY_IDS:
        image = images[image_id]
        download(f"{BASE_URL}/{image['file_name']}", GALLERY_DIR / image["file_name"])
        anns = [a for a in annotations[image_id] if not a.get("iscrowd", 0)]
        entries.append(
            {
                "id": image_id,
                "file_name": image["file_name"],
                "width": image["width"],
                "height": image["height"],
                "coco_url": image["coco_url"],
                "annotated_persons": len(anns),
                "annotated_with_8plus_keypoints": sum(a["num_keypoints"] >= 8 for a in anns),
            }
        )
        print(f"[galerie] {image['file_name']}")
    manifest = {
        "name": "PoseVision — galerie multi-personnes",
        "source": "COCO val2017",
        "note": "Images de démonstration qualitative ; elles ne font pas partie de l'évaluation chiffrée.",
        "images": entries,
    }
    (ROOT / "data" / "samples" / "manifest.json").write_text(
        json.dumps(manifest, ensure_ascii=False, indent=2), encoding="utf-8"
    )


if __name__ == "__main__":
    main()
    prepare_gallery()
