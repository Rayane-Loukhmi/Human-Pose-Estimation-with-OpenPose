"""Sélectionne et télécharge un sous-ensemble MPII pour la classification de posture.

Le script télécharge, si nécessaire, les annotations officielles MPII (MPI) et
le miroir Hugging Face des images (Voxel51/MPII_Human_Pose_Dataset), puis
construit un échantillon équilibré :

    debout      : activité MPII contenant « standing »
    assis       : activité MPII contenant « sitting »
    bras_leves  : règle géométrique sur les points MPII (deux poignets au-dessus
                  des épaules et du cou)

Les vidéos sources sont réparties entre train et test sans recouvrement
(GroupShuffle par vidéo) pour éviter une fuite de données entre images proches.

Exécution (Python 3.12 recommandé) :
    python scripts/prepare_mpii_subset.py
"""

from __future__ import annotations

import argparse
import collections
import concurrent.futures
import hashlib
import io
import json
import math
import tarfile
import time
import zipfile
from pathlib import Path
from typing import Any

import numpy as np
import requests
import scipy.io as sio
from huggingface_hub import HfApi

ROOT = Path(__file__).resolve().parents[1]
MPII = ROOT / "data" / "mpii"
OFFICIAL = MPII / "official"
IMAGES = MPII / "images"
HF_REPO = "Voxel51/MPII_Human_Pose_Dataset"
HF_BASE = f"https://huggingface.co/datasets/{HF_REPO}/resolve/main"
ANNOTATIONS_TAR = "https://download.openmmlab.com/mmpose/datasets/mpii_annotations.tar"
OFFICIAL_ZIP = "https://datasets.d2.mpi-inf.mpg.de/andriluka14cvpr/mpii_human_pose_v1_u12_2.zip"

TRAIN_PER_CLASS = 120
TEST_PER_CLASS = 30
MAX_PER_VIDEO = 4
CLASSES = ("debout", "assis", "bras_leves")
CLASS_LABELS_FR = {
    "debout": "Debout",
    "assis": "Assis",
    "bras_leves": "Bras levés",
}


def stable_hash(value: str) -> str:
    return hashlib.sha256(value.encode("utf-8")).hexdigest()


def download_file(url: str, destination: Path) -> None:
    destination.parent.mkdir(parents=True, exist_ok=True)
    tmp = destination.with_suffix(destination.suffix + ".part")
    with requests.get(url, stream=True, timeout=120) as response:
        response.raise_for_status()
        with tmp.open("wb") as handle:
            for chunk in response.iter_content(chunk_size=1 << 18):
                if chunk:
                    handle.write(chunk)
    tmp.replace(destination)


def ensure_annotations() -> tuple[Path, Path, Path]:
    """Retourne (mat_officiel, json_train, json_val), en téléchargeant si besoin."""
    MPII.mkdir(parents=True, exist_ok=True)
    train_json = MPII / "mpii_train.json"
    val_json = MPII / "mpii_val.json"
    if not (train_json.exists() and val_json.exists()):
        tar_path = MPII / "mpii_annotations.tar"
        if not tar_path.exists():
            print("Téléchargement des annotations MMPose MPII (≈ 78 Mo)…")
            download_file(ANNOTATIONS_TAR, tar_path)
        with tarfile.open(tar_path) as archive:
            for member in archive.getmembers():
                if member.name in {"mpii_train.json", "mpii_val.json"}:
                    extracted = archive.extractfile(member)
                    if extracted is not None:
                        (MPII / Path(member.name).name).write_bytes(extracted.read())

    mat_files = list(OFFICIAL.rglob("*.mat"))
    if not mat_files:
        zip_path = MPII / "mpii_human_pose_v1_u12_2.zip"
        if not zip_path.exists():
            print("Téléchargement des annotations officielles MPII (≈ 12 Mo)…")
            download_file(OFFICIAL_ZIP, zip_path)
        with zipfile.ZipFile(zip_path) as archive:
            for member in archive.namelist():
                if member.endswith(".mat") or member.lower().endswith("readme.md") or member.endswith("bsd.txt"):
                    archive.extract(member, OFFICIAL)
        mat_files = list(OFFICIAL.rglob("*.mat"))
    if not mat_files:
        raise FileNotFoundError("Annotation .mat officielle introuvable après extraction.")
    return mat_files[0], train_json, val_json


def load_candidates() -> list[dict[str, Any]]:
    mat_path, train_json, val_json = ensure_annotations()
    release = sio.loadmat(str(mat_path), squeeze_me=True, struct_as_record=False)["RELEASE"]

    annotations: dict[str, dict[str, Any]] = {}
    for split, path in (("train", train_json), ("val", val_json)):
        for item in json.loads(path.read_text(encoding="utf-8")):
            annotations[item["image"]] = {
                "joints": item["joints"],
                "joints_vis": item["joints_vis"],
                "split_mmpose": split,
                "scale": item.get("scale"),
                "center": item.get("center"),
            }

    candidates: list[dict[str, Any]] = []
    for idx, (ann, activity) in enumerate(zip(release.annolist, release.act)):
        try:
            image_name = str(ann.image.name)
            activity_name = str(activity.act_name)
            category_name = str(activity.cat_name)
        except Exception:
            continue
        if image_name not in annotations or not activity_name or activity_name == "[]":
            continue
        data = annotations[image_name]
        joints = np.asarray(data["joints"], dtype=float)
        visible = np.asarray(data["joints_vis"], dtype=float)
        if joints.shape != (16, 2) or visible.shape != (16,):
            continue
        label: str | None = None
        lower = activity_name.lower()
        if "sitting" in lower:
            label = "assis"
        elif "standing" in lower:
            label = "debout"
        elif all(visible[k] > 0 for k in (8, 10, 12, 13, 15)):
            # Règle géométrique : les deux poignets au-dessus des épaules et du cou.
            # Indices MPII : 8 = cou haut, 10 = poignet droit, 12 = épaule droite,
            # 13 = épaule gauche, 15 = poignet gauche, 9 = sommet de la tête.
            head_height = max(float(joints[9, 1] - joints[8, 1]), 1.0)
            if (
                joints[10, 1] < joints[12, 1] - 0.10 * head_height
                and joints[15, 1] < joints[13, 1] - 0.10 * head_height
                and joints[10, 1] < joints[8, 1]
                and joints[15, 1] < joints[8, 1]
            ):
                label = "bras_leves"
        if label is None:
            continue
        video_id = getattr(ann, "vididx", None)
        if video_id is None or (isinstance(video_id, float) and math.isnan(video_id)):
            video_id = "img:" + image_name
        else:
            video_id = f"vid:{int(video_id)}"
        candidates.append(
            {
                "image": image_name,
                "label": label,
                "activity": activity_name,
                "category": category_name,
                "video_id": video_id,
                "split_mmpose": data["split_mmpose"],
                "mpii_joints": joints.round(2).tolist(),
                "mpii_joints_vis": visible.astype(int).tolist(),
            }
        )
    return candidates


def select_subset(candidates: list[dict[str, Any]]) -> dict[str, list[dict[str, Any]]]:
    """Sélection équilibrée avec séparation des vidéos entre train et test."""
    by_class: dict[str, list[dict[str, Any]]] = collections.defaultdict(list)
    for item in candidates:
        by_class[item["label"]].append(item)

    selected: dict[str, list[dict[str, Any]]] = {"train": [], "val": []}
    test_videos: set[str] = set()
    chosen_images: set[str] = set()

    def grouped(items: list[dict[str, Any]], salt: str) -> list[tuple[str, list[dict[str, Any]]]]:
        groups: dict[str, list[dict[str, Any]]] = collections.defaultdict(list)
        for item in items:
            groups[item["video_id"]].append(item)
        ordered = []
        for video_id, group in groups.items():
            group.sort(key=lambda item: stable_hash(salt + item["image"]))
            ordered.append((video_id, group[:MAX_PER_VIDEO]))
        ordered.sort(key=lambda pair: stable_hash(salt + pair[0]))
        return ordered

    # Test : groupes de vidéos dédiés, sans partage avec l'entraînement.
    for label in CLASSES:
        target = TEST_PER_CLASS
        for video_id, group in grouped(by_class[label], "test-" + label):
            if len([x for x in selected["val"] if x["label"] == label]) >= target:
                break
            if video_id in {item["video_id"] for item in selected["train"]}:
                continue
            for item in group:
                if item["image"] not in chosen_images and len([x for x in selected["val"] if x["label"] == label]) < target:
                    selected["val"].append(item)
                    chosen_images.add(item["image"])
            test_videos.add(video_id)

    # Entraînement : groupes distincts des vidéos de test.
    for label in CLASSES:
        target = TRAIN_PER_CLASS
        for video_id, group in grouped(by_class[label], "train-" + label):
            if len([x for x in selected["train"] if x["label"] == label]) >= target:
                break
            if video_id in test_videos:
                continue
            for item in group:
                if item["image"] not in chosen_images and len([x for x in selected["train"] if x["label"] == label]) < target:
                    selected["train"].append(item)
                    chosen_images.add(item["image"])
    return selected


def build_hf_index() -> dict[str, str]:
    """Retourne nom de fichier -> chemin dans le dépôt Hugging Face."""
    api = HfApi()
    index: dict[str, str] = {}
    for entry in api.list_repo_tree(HF_REPO, repo_type="dataset", recursive=True):
        path = getattr(entry, "path", "")
        if path.lower().endswith(".jpg"):
            index[Path(path).name] = path
    return index


def download_one(session: requests.Session, filename: str, remote_path: str) -> tuple[str, int]:
    destination = IMAGES / filename
    if destination.exists() and destination.stat().st_size > 1000:
        return filename, destination.stat().st_size
    url = f"{HF_BASE}/{remote_path}?download=true"
    last_error: Exception | None = None
    for attempt in range(4):
        try:
            response = session.get(url, timeout=90)
            response.raise_for_status()
            tmp = destination.with_suffix(".part")
            tmp.write_bytes(response.content)
            tmp.replace(destination)
            return filename, len(response.content)
        except Exception as exc:  # pragma: no cover - dépend du réseau
            last_error = exc
            time.sleep(1.5 * (attempt + 1))
    raise RuntimeError(f"Téléchargement impossible pour {filename} : {last_error}")


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--skip-download", action="store_true", help="Ne télécharge pas les images (manifest seulement).")
    args = parser.parse_args()
    MPII.mkdir(parents=True, exist_ok=True)
    IMAGES.mkdir(parents=True, exist_ok=True)

    candidates = load_candidates()
    counts = collections.Counter((item["label"], item["split_mmpose"]) for item in candidates)
    print("Candidats MPII admissibles :", dict(counts))
    selected = select_subset(candidates)
    all_items = selected["train"] + selected["val"]
    for item in selected["train"]:
        item["split"] = "train"
    for item in selected["val"]:
        item["split"] = "val"
    for item in all_items:
        item["path"] = f"data/mpii/images/{item['image']}"

    # Sanity checks : équilibre, absence de doublon, séparation des vidéos.
    train_videos = {item["video_id"] for item in selected["train"]}
    test_videos = {item["video_id"] for item in selected["val"]}
    if train_videos & test_videos:
        raise AssertionError(f"Fuite de vidéos entre train et test : {train_videos & test_videos}")
    if len({item["image"] for item in all_items}) != len(all_items):
        raise AssertionError("Image dupliquée dans la sélection.")
    for split in ("train", "val"):
        split_counts = collections.Counter(item["label"] for item in selected[split])
        print(f"{split}: {dict(split_counts)} — {len(selected[split])} images, "
              f"{len({i['video_id'] for i in selected[split]})} vidéos")

    if not args.skip_download:
        index = build_hf_index()
        missing = [item["image"] for item in all_items if item["image"] not in index]
        if missing:
            raise AssertionError(f"Images absentes du miroir HF : {missing[:10]}")
        session = requests.Session()
        session.headers.update({"User-Agent": "PoseVision-Sujet9/2.0"})
        downloaded = 0
        with concurrent.futures.ThreadPoolExecutor(max_workers=8) as pool:
            futures = [
                pool.submit(download_one, session, item["image"], index[item["image"]])
                for item in all_items
            ]
            for k, future in enumerate(concurrent.futures.as_completed(futures), start=1):
                name, size = future.result()
                downloaded += 1
                if downloaded % 25 == 0 or downloaded == len(futures):
                    print(f"Images prêtes : {downloaded}/{len(futures)} (dernière : {name}, {size // 1024} Ko)")

    manifest = {
        "name": "PoseVision — sous-ensemble MPII pour reconnaissance de posture",
        "subject": "Sujet 9 — Human Pose Estimation with OpenPose (Image / Vidéo)",
        "dataset": "MPII Human Pose Dataset v1.0",
        "sources": {
            "official_annotations": OFFICIAL_ZIP,
            "mmpose_annotations": ANNOTATIONS_TAR,
            "images_mirror": f"https://huggingface.co/datasets/{HF_REPO}",
            "official_page": "https://www.mpi-inf.mpg.de/departments/computer-vision-and-machine-learning/software-and-datasets/mpii-human-pose-dataset",
        },
        "license_note": (
            "Annotations MPII librement disponibles pour la recherche ; usage commercial interdit "
            "car les images appartiennent à leurs auteurs d'origine (YouTube). "
            "Voir https://www.mpi-inf.mpg.de/departments/computer-vision-and-machine-learning/software-and-datasets/mpii-human-pose-dataset"
        ),
        "class_definition": {
            "debout": "Activité MPII contenant « standing ».",
            "assis": "Activité MPII contenant « sitting ».",
            "bras_leves": "Règle géométrique : les deux poignets sont au-dessus des épaules et du cou (visibilité > 0), hors activités sitting/standing.",
        },
        "selection": {
            "train_per_class": TRAIN_PER_CLASS,
            "test_per_class": TEST_PER_CLASS,
            "max_per_video": MAX_PER_VIDEO,
            "group_split": "Vidéos sources disjointes entre train et test (hash SHA-256 déterministe).",
            "seed": "SHA-256 stable, sans tirage aléatoire à l'exécution.",
        },
        "counts": {
            "train": dict(collections.Counter(item["label"] for item in selected["train"])),
            "val": dict(collections.Counter(item["label"] for item in selected["val"])),
            "total": len(all_items),
        },
        "videos": {"train": len(train_videos), "val": len(test_videos)},
        "images": sorted(all_items, key=lambda x: (x["split_mmpose"], x["label"], x["image"])),
    }
    (MPII / "manifest.json").write_text(json.dumps(manifest, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"Manifeste écrit : {MPII / 'manifest.json'} ({len(all_items)} images)")


if __name__ == "__main__":
    main()
