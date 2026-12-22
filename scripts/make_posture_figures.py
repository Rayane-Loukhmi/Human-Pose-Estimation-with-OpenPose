"""Génère les figures, exemples et la vidéo de démonstration du sujet 9.

Usage (Python 3.12) :
    python scripts/make_posture_figures.py
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

import cv2
import matplotlib
import mediapipe as mp  # noqa: F401  — importer avant pandas (conflit DLL Windows)

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from sklearn.decomposition import PCA

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from src.pose_mediapipe import Pose33Result, draw_pose33  # noqa: E402
from src.posture_features import normalized_feature_names  # noqa: E402
from src.realtime import run_source  # noqa: E402

BG, INK, CORAL, TEAL, GOLD, MUTED, GRID = "#FAF7F0", "#132238", "#E76F51", "#147D8C", "#E3A72F", "#66706B", "#D9CEBC"
CLASSES = ["debout", "assis", "bras_leves"]
LABELS = {"debout": "Debout", "assis": "Assis", "bras_leves": "Bras levés"}
COLORS = {"debout": TEAL, "assis": GOLD, "bras_leves": CORAL}
OUT = ROOT / "outputs" / "posture"
EXAMPLES = ROOT / "outputs" / "examples"
VIDEOS = ROOT / "outputs" / "videos"


def setup() -> None:
    plt.rcParams.update({
        "font.family": "DejaVu Sans", "figure.facecolor": BG, "axes.facecolor": BG,
        "axes.edgecolor": GRID, "axes.titleweight": "bold", "axes.titlecolor": INK,
        "xtick.color": MUTED, "ytick.color": MUTED, "axes.labelcolor": INK,
        "axes.spines.top": False, "axes.spines.right": False,
    })


def save(fig, name: str, dpi: int = 170) -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    fig.savefig(OUT / name, dpi=dpi, bbox_inches="tight", facecolor=BG, pad_inches=0.12)
    plt.close(fig)
    print("[figure]", name)


def make_examples(manifest: dict, raw: pd.DataFrame, predictions: pd.DataFrame) -> None:
    setup()
    OUT.mkdir(parents=True, exist_ok=True)
    EXAMPLES.mkdir(parents=True, exist_ok=True)
    # Sélection : exemples de validation correctement classés par SVM.
    selected: list[dict] = []
    for label in CLASSES:
        candidates = predictions[(predictions["split"] == "val") & (predictions["label"] == label) & (predictions["pred_svm"] == label)].sort_values(
            f"proba_svm_{label}", ascending=False
        )
        count = 0
        for _, row in candidates.iterrows():
            if row["image"] in set(raw["image"]):
                selected.append({"image": row["image"], "label": label, "activity": row["activity"], "confidence": float(row[f"proba_svm_{label}"])})
                count += 1
                if count >= 3:
                    break
    # Compléter avec des images détectées si besoin.
    for label in CLASSES:
        have = {x["image"] for x in selected if x["label"] == label}
        if len(have) < 3:
            for _, row in raw[raw["label"] == label].iterrows():
                if row["image"] not in {x["image"] for x in selected}:
                    selected.append({"image": row["image"], "label": label, "activity": row["activity"], "confidence": None})
                if len([x for x in selected if x["label"] == label]) >= 3:
                    break
    raw_by = raw.set_index("image")
    examples_dir = ROOT / "data" / "mpii" / "examples"
    examples_dir.mkdir(parents=True, exist_ok=True)
    example_rows = []
    for item in selected[:9]:
        source = ROOT / "data" / "mpii" / "images" / item["image"]
        target = examples_dir / item["image"]
        if source.exists() and not target.exists():
            target.write_bytes(source.read_bytes())
        example_rows.append({
            "image": item["image"], "label": item["label"], "activity": item["activity"],
            "confidence": item["confidence"],
        })
    pd.DataFrame(example_rows).to_csv(ROOT / "data" / "mpii" / "examples.csv", index=False, encoding="utf-8")
    fig, axes = plt.subplots(3, 3, figsize=(12.0, 9.0))
    for idx, item in enumerate(selected[:9]):
        ax = axes.ravel()[idx]
        image = cv2.imread(str(ROOT / "data" / "mpii" / "images" / item["image"]))
        row = raw_by.loc[item["image"]]
        img_lm = np.asarray([[row[f"img_{j:02d}_{f}"] for f in ("x", "y", "z", "visibility", "presence")] for j in range(33)], dtype=np.float32)
        annotated = draw_pose33(image, Pose33Result(img_lm, None, 0.0, (image.shape[1], image.shape[0])), label=LABELS[item["label"]])
        ax.imshow(cv2.cvtColor(annotated, cv2.COLOR_BGR2RGB))
        ax.set_title(f"{LABELS[item['label']]} — {item['image']}", fontsize=10.5, loc="left", pad=6)
        ax.set_xticks([]); ax.set_yticks([])
        for spine in ax.spines.values():
            spine.set_color(GRID)
    fig.suptitle("MPII → MediaPipe Pose : exemples des trois classes de posture", x=0.025, y=1.012, ha="left", fontsize=16, fontweight="bold")
    fig.text(0.025, 0.988, "33 points détectés sur CPU ; le libellé affiché est la classe de référence MPII, pas une prédiction du classifieur.", fontsize=9.3, color=MUTED, va="top")
    fig.tight_layout(rect=(0, 0, 1, 0.965), h_pad=1.2, w_pad=0.7)
    save(fig, "dataset_examples.png")

    # Exemple vedette pour le README (un bras levé correctement prédit).
    for item in selected:
        if item["label"] == "bras_leves" and item["confidence"] is not None:
            image = cv2.imread(str(ROOT / "data" / "mpii" / "images" / item["image"]))
            row = raw_by.loc[item["image"]]
            img_lm = np.asarray([[row[f"img_{j:02d}_{f}"] for f in ("x", "y", "z", "visibility", "presence")] for j in range(33)], dtype=np.float32)
            annotated = draw_pose33(image, Pose33Result(img_lm, None, 0.0, (image.shape[1], image.shape[0])), label=LABELS[item["label"]], confidence=item["confidence"])
            cv2.imwrite(str(EXAMPLES / "posture_bras_leves.jpg"), annotated, [cv2.IMWRITE_JPEG_QUALITY, 93])
            print("[exemple]", item["image"], "confiance", round(item["confidence"], 3))
            break


def make_matrices(metrics: dict) -> None:
    setup()
    fig, axes = plt.subplots(1, 2, figsize=(10.6, 4.7))
    for ax, key, title in zip(axes, ("knn", "svm"), ("KNN (k = 9, distance)", "SVM RBF (C = 10, γ = 0,001)")):
        m = metrics["metrics"][key]
        matrix = np.asarray(m["confusion_matrix"])
        row_sums = matrix.sum(axis=1, keepdims=True)
        normalized = matrix / np.maximum(row_sums, 1)
        im = ax.imshow(normalized, cmap="YlGnBu", vmin=0, vmax=1)
        ax.set_xticks(range(3)); ax.set_yticks(range(3))
        ax.set_xticklabels([LABELS[c] for c in CLASSES]); ax.set_yticklabels([LABELS[c] for c in CLASSES])
        ax.set_xlabel("Classe prédite"); ax.set_ylabel("Classe réelle")
        for i in range(3):
            for j in range(3):
                ax.text(j, i, f"{matrix[i, j]}\n{normalized[i, j] * 100:.0f} %", ha="center", va="center",
                        color="white" if normalized[i, j] > 0.55 else INK, fontsize=9.6, fontweight="bold" if i == j else "normal")
        ax.set_title(f"{title}\nAccuracy = {m['accuracy'] * 100:.1f} % · F1 macro = {m['macro_f1'] * 100:.1f} %", loc="left", fontsize=10.5, pad=9)
    fig.suptitle("Matrices de confusion sur les 78 images de test (vidéos disjointes)", x=0.025, y=1.025, ha="left", fontsize=15, fontweight="bold")
    fig.tight_layout(rect=(0, 0, 1, 0.94), w_pad=2.1)
    save(fig, "confusion_matrices.png")

    fig, ax = plt.subplots(figsize=(7.8, 4.2))
    rows = []
    for key, label in (("knn", "KNN"), ("svm", "SVM"), ("baseline", "Baseline majoritaire")):
        m = metrics["metrics"][key]
        rows.append((label, m["accuracy"] * 100, m["balanced_accuracy"] * 100, m["macro_f1"] * 100))
    x = np.arange(len(rows)); width = 0.25
    for j, (name, color) in enumerate((("Accuracy", INK), ("Balanced accuracy", TEAL), ("F1 macro", CORAL))):
        values = [r[j + 1] for r in rows]
        bars = ax.bar(x + (j - 1) * width, values, width, label=name, color=color)
        for bar, value in zip(bars, values):
            ax.text(bar.get_x() + bar.get_width() / 2, bar.get_height() + 1.3, f"{value:.0f}", ha="center", fontsize=8.0, color=INK)
    ax.set_xticks(x); ax.set_xticklabels([r[0] for r in rows]); ax.set_ylim(0, 100)
    ax.set_ylabel("Score (%)"); ax.grid(True, axis="y", alpha=0.45); ax.set_axisbelow(True)
    ax.legend(loc="lower center", ncol=3, bbox_to_anchor=(0.5, -0.33))
    ax.set_title("Comparaison des modèles sur le test tenu à l'écart", loc="left", pad=16)
    fig.tight_layout()
    save(fig, "model_comparison.png")


def make_pca(metrics: dict) -> None:
    setup()
    frame = pd.read_csv(ROOT / "data" / "mpii" / "processed" / "features.csv")
    names = normalized_feature_names()
    train = frame[frame["split"] == "train"].reset_index(drop=True)
    test = frame[frame["split"] == "val"].reset_index(drop=True)
    pca = PCA(n_components=2, random_state=42).fit(train[names].to_numpy(float))
    Xtr, Xte = pca.transform(train[names].to_numpy(float)), pca.transform(test[names].to_numpy(float))
    fig, ax = plt.subplots(figsize=(8.4, 5.7))
    for label in CLASSES:
        mt = (train["label"] == label).to_numpy(); mv = (test["label"] == label).to_numpy()
        ax.scatter(Xtr[mt, 0], Xtr[mt, 1], s=26, alpha=0.45, color=COLORS[label], label=f"{LABELS[label]} — train")
        ax.scatter(Xte[mv, 0], Xte[mv, 1], s=55, alpha=0.95, color=COLORS[label], edgecolor=BG, linewidth=1.0, marker="o",
                   label=f"{LABELS[label]} — test")
    ax.set_xlabel(f"PC1 ({pca.explained_variance_ratio_[0] * 100:.1f} % de variance)")
    ax.set_ylabel(f"PC2 ({pca.explained_variance_ratio_[1] * 100:.1f} % de variance)")
    ax.set_title("Projection PCA des configurations géométriques (33 points × 3 coordonnées)", loc="left", pad=16, fontsize=12.3)
    ax.grid(True, alpha=0.4); ax.legend(ncol=2, fontsize=8.0, loc="best")
    save(fig, "feature_pca.png")


def make_demo_video(manifest: dict, predictions: pd.DataFrame) -> None:
    EXAMPLES.mkdir(parents=True, exist_ok=True)
    VIDEOS.mkdir(parents=True, exist_ok=True)
    fps = 20
    frames_per_class = 24
    chosen = []
    for label in CLASSES:
        cands = predictions[(predictions["split"] == "val") & (predictions["label"] == label) & (predictions["pred_svm"] == label)].sort_values(
            f"proba_svm_{label}", ascending=False
        )
        for _, row in cands.iterrows():
            image = cv2.imread(str(ROOT / "data" / "mpii" / "images" / row["image"]))
            if image is not None:
                chosen.append((label, row["image"], image))
                break
    if not chosen:
        raise RuntimeError("Aucune image correctement classée pour la vidéo de démonstration.")
    W, H = 640, 480
    video_path = VIDEOS / "demo_posture.mp4"
    writer = cv2.VideoWriter(str(video_path), cv2.VideoWriter_fourcc(*"mp4v"), fps, (W, H))
    for label, image_name, image in chosen:
        h, w = image.shape[:2]
        scale0 = max(W / w, H / h)
        for t in range(frames_per_class):
            phase = t / max(frames_per_class - 1, 1)
            scale = scale0 * (1.02 + 0.05 * phase)
            nw, nh = int(w * scale), int(h * scale)
            resized = cv2.resize(image, (nw, nh), interpolation=cv2.INTER_AREA)
            max_x, max_y = max(0, nw - W), max(0, nh - H)
            x0 = int(max_x * (0.25 + 0.5 * phase)); y0 = int(max_y * (0.35 + 0.2 * np.sin(phase * np.pi)))
            crop = resized[y0:y0 + H, x0:x0 + W]
            writer.write(crop)
    writer.release()
    print(f"[vidéo] {video_path.relative_to(ROOT)} ({len(chosen) * frames_per_class} trames, {fps} fps)")

    summaries: dict[str, dict] = {}
    for smooth in (False, True):
        key = "smooth" if smooth else "raw"
        summary = run_source(
            source=str(video_path), model_key="svm", display=False, output_video=None,
            max_frames=None, smooth=smooth,
        )
        summaries[key] = summary
        print(f"[vidéo {key}]", {k: summary[k] for k in ("frames_processed", "fps_moyen", "counts")})
    # On refait une passe propre pour le résumé "smooth" après le test "raw".
    (OUT / "demo_video.json").write_text(json.dumps(summaries, ensure_ascii=False, indent=2), encoding="utf-8")


def main() -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    manifest = json.loads((ROOT / "data" / "mpii" / "manifest.json").read_text(encoding="utf-8"))
    raw = pd.read_csv(ROOT / "data" / "mpii" / "processed" / "landmarks_33.csv", encoding="utf-8")
    raw = raw[raw["detected"] == 1].reset_index(drop=True)
    predictions = pd.read_csv(OUT / "test_predictions.csv", encoding="utf-8")
    predictions = predictions.merge(raw[["image", "split"]], on="image", how="left", suffixes=("", "_raw"))
    metrics = json.loads((OUT / "metrics.json").read_text(encoding="utf-8"))
    make_examples(manifest, raw, predictions)
    make_matrices(metrics)
    make_pca(metrics)
    make_demo_video(manifest, predictions)


if __name__ == "__main__":
    main()
