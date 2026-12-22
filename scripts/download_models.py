"""Télécharge et vérifie le modèle OpenPose BODY_25.

Usage :
    python scripts/download_models.py
    python scripts/download_models.py --force
"""

from __future__ import annotations

import argparse
import hashlib
import sys
from pathlib import Path

import requests

ROOT = Path(__file__).resolve().parents[1]
BASE_URL = "https://huggingface.co/camenduru/openpose/resolve/main/models/pose/body_25"
FILES = {
    "pose_deploy.prototxt": {
        "url": f"{BASE_URL}/pose_deploy.prototxt",
        "sha256": "44d6ed3a5268d8d41ca59b3a040491277d876975c3234d82cf7ec0539b4b1f61",
    },
    "pose_iter_584000.caffemodel": {
        "url": f"{BASE_URL}/pose_iter_584000.caffemodel",
        "sha256": "44e3d7ebd8c8b62d4366d67127f1b562611a9e8fd0f4f3cdeeb4bb4a6ed12be6",
    },
}


def sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for block in iter(lambda: handle.read(1 << 20), b""):
            digest.update(block)
    return digest.hexdigest()


def download(url: str, destination: Path) -> None:
    destination.parent.mkdir(parents=True, exist_ok=True)
    temporary = destination.with_suffix(destination.suffix + ".part")
    with requests.get(url, stream=True, timeout=60) as response:
        response.raise_for_status()
        total = int(response.headers.get("content-length", 0))
        done = 0
        with temporary.open("wb") as handle:
            for chunk in response.iter_content(chunk_size=1 << 18):
                if not chunk:
                    continue
                handle.write(chunk)
                done += len(chunk)
                if total:
                    print(f"\r  {done / 1e6:6.1f} / {total / 1e6:6.1f} Mio", end="", flush=True)
    print()
    temporary.replace(destination)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--force", action="store_true", help="Retélécharge même si le fichier est valide.")
    args = parser.parse_args()
    models_dir = ROOT / "models"
    ok = True
    for name, info in FILES.items():
        destination = models_dir / name
        expected = info["sha256"]
        if destination.exists() and not args.force:
            actual = sha256(destination)
            if expected.startswith("TO_FILL_") or actual == expected:
                print(f"[ok] {name} déjà présent ({destination.stat().st_size} octets)")
                continue
            print(f"[empreinte différente] {name} : {actual}")
        print(f"[téléchargement] {info['url']}")
        try:
            download(info["url"], destination)
        except Exception as exc:
            print(f"[erreur] {exc}", file=sys.stderr)
            ok = False
            continue
        actual = sha256(destination)
        print(f"  SHA-256 : {actual}")
        if not expected.startswith("TO_FILL_") and actual != expected:
            print(f"[erreur] empreinte inattendue pour {name}", file=sys.stderr)
            ok = False
    if not ok:
        sys.exit(1)
    print("Modèle prêt dans models/.")


if __name__ == "__main__":
    main()
