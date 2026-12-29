"""Crée l'archive de livraison (sans les poids OpenPose) et le manifeste SHA-256."""

from __future__ import annotations

import hashlib
import json
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DIST = ROOT / "dist"
ARCHIVE = DIST / "PoseVision_Sujet9_Posture_v2.zip"


def sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1 << 20), b""):
            digest.update(chunk)
    return digest.hexdigest()


def wanted(path: Path) -> bool:
    rel = path.relative_to(ROOT).as_posix()
    if any(part in {"__pycache__", ".git", ".venv", "gallery_candidates"} for part in path.parts):
        return False
    if rel.startswith("dist/"):
        return False
    if rel in {"models/pose_iter_584000.caffemodel", "models/pose_deploy.prototxt"}:
        return False
    if rel.startswith("data/mpii/images/") or rel.startswith("data/mpii/official/"):
        return False
    if rel in {
        "data/mpii/mpii_annotations.tar", "data/mpii/mpii_train.json", "data/mpii/mpii_val.json",
        "data/mpii/mpii_test.json", "data/mpii/mpii_trainval.json", "data/mpii/mpii_gt_val.mat",
        "data/mpii/mpii_human_pose_v1_u12_2.zip",
    }:
        return False
    if rel in {"data/annotations_trainval2017.zip", "data/annotations/instances_val2017.json"}:
        return False
    if "examples" in rel.split("/") and (path.name.startswith("contact_") or path.name.startswith("test_")):
        return False
    if path.suffix.lower() in {".pyc", ".pyo", ".log"} or path.name.startswith("~$"):
        return False
    if path.name.startswith(".~lock.") or path.name == "pptx_15slides_dump.txt":
        return False
    if path.name.endswith(".part"):
        return False
    return True


def main() -> None:
    DIST.mkdir(exist_ok=True)
    files = sorted(p for p in ROOT.rglob("*") if p.is_file() and wanted(p))
    if ARCHIVE.exists():
        ARCHIVE.unlink()
    with zipfile.ZipFile(ARCHIVE, "w", compression=zipfile.ZIP_DEFLATED, compresslevel=6) as zf:
        for path in files:
            zf.write(path, "PoseVision/" + path.relative_to(ROOT).as_posix())
    print(f"Archive : {ARCHIVE} ({ARCHIVE.stat().st_size / 1e6:.1f} Mo, {len(files)} fichiers)")
    deliverables = [
        ROOT / "rapport" / "Rapport_PoseVision.pdf",
        ROOT / "rapport" / "Rapport_PoseVision.docx",
        ROOT / "presentation" / "Soutenance_PoseVision.pdf",
        ROOT / "presentation" / "Soutenance_PoseVision.pptx",
        ARCHIVE,
    ]
    lines = []
    for path in deliverables:
        lines.append(f"{sha256(path)}  {path.relative_to(ROOT).as_posix()}")
    (DIST / "SHA256SUMS.txt").write_text("\n".join(lines) + "\n", encoding="utf-8")
    manifest = {
        "projet": "PoseVision Posture — Sujet 9 (MediaPipe 33 points, KNN/SVM, MPII, webcam)",
        "date": "2026-12-22",
        "archive": ARCHIVE.name,
        "archive_sha256": sha256(ARCHIVE),
        "archive_size_bytes": ARCHIVE.stat().st_size,
        "fichiers_inclus": len(files),
        "exclusions": [
            "poids et prototxt OpenPose (licence académique, à télécharger localement)",
            "images MPII brutes et annotations sources téléchargées (restaurables via scripts/prepare_mpii_subset.py)",
            "archive zip des annotations et annotations instances non utilisées",
            "candidats de galerie et planches de contact",
        ],
        "livrables": [
            {"chemin": p.relative_to(ROOT).as_posix(), "taille_octets": p.stat().st_size, "sha256": sha256(p)}
            for p in deliverables
        ],
    }
    (DIST / "MANIFESTE_LIVRAISON.json").write_text(
        json.dumps(manifest, ensure_ascii=False, indent=2), encoding="utf-8"
    )
    print("Manifeste SHA-256 écrit.")


if __name__ == "__main__":
    main()
