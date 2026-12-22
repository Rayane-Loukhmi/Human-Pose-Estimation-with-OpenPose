"""Génère les figures du rapport et de la soutenance à partir des résultats réels.

Usage :
    python scripts/make_figures.py

Toutes les figures sont écrites dans outputs/figures/.
"""

from __future__ import annotations

import ast
import json
import sys
from pathlib import Path
from typing import Any

import cv2
import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from matplotlib.colors import LinearSegmentedColormap
from matplotlib.patches import FancyArrowPatch, FancyBboxPatch
from scipy.stats import spearmanr

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from src.body25 import (  # noqa: E402
    COCO17_NAMES,
    GROUP_COLORS_BGR,
    PART_GROUPS,
    PART_NAMES,
    RENDER_PAIRS,
)
from src.drawing import make_heatmap_figure  # noqa: E402
from src.engine import OpenPoseBODY25  # noqa: E402
from src.evaluation import bootstrap_ci  # noqa: E402

FIG = ROOT / "outputs" / "figures"
METRICS = ROOT / "outputs" / "metrics"
BG = "#FAF7F0"
INK = "#132238"
CORAL = "#E76F51"
TEAL = "#147D8C"
GOLD = "#E3A72F"
MUTED = "#6B756F"
GRID = "#DCD2C2"
SKY = "#4D8FB7"
PLUM = "#8C6BB1"

STRATUM_COLORS = {"grande": TEAL, "moyenne": GOLD, "petite": CORAL}


def setup_style() -> None:
    plt.rcParams.update(
        {
            "font.family": "DejaVu Sans",
            "font.size": 10,
            "axes.titlesize": 13,
            "axes.titleweight": "bold",
            "axes.titlecolor": INK,
            "axes.labelsize": 10.5,
            "axes.labelcolor": INK,
            "axes.edgecolor": GRID,
            "axes.linewidth": 0.9,
            "xtick.color": MUTED,
            "ytick.color": MUTED,
            "text.color": INK,
            "figure.facecolor": BG,
            "axes.facecolor": BG,
            "savefig.facecolor": BG,
            "grid.color": GRID,
            "grid.linewidth": 0.8,
            "grid.alpha": 0.65,
            "axes.spines.top": False,
            "axes.spines.right": False,
            "legend.frameon": False,
            "legend.fontsize": 9.2,
        }
    )


def save(fig: plt.Figure, filename: str, dpi: int = 170) -> None:
    FIG.mkdir(parents=True, exist_ok=True)
    fig.savefig(
        FIG / filename, dpi=dpi, bbox_inches="tight", pad_inches=0.14,
        facecolor=fig.get_facecolor(),
    )
    plt.close(fig)
    print(f"[figure] {filename}")


def rounded_box(
    ax: plt.Axes,
    xy: tuple[float, float],
    width: float,
    height: float,
    face: str,
    edge: str,
    radius: float = 0.15,
    linewidth: float = 1.0,
    zorder: int = 2,
) -> FancyBboxPatch:
    patch = FancyBboxPatch(
        xy, width, height,
        boxstyle=f"round,pad=0.02,rounding_size={radius}",
        linewidth=linewidth, edgecolor=edge, facecolor=face, zorder=zorder,
    )
    ax.add_patch(patch)
    return patch


def arrow(ax: plt.Axes, start: tuple[float, float], end: tuple[float, float], color: str = INK, rad: float = 0.0, lw: float = 1.6) -> None:
    ax.add_patch(
        FancyArrowPatch(
            start, end, arrowstyle="-|>", mutation_scale=12, linewidth=lw,
            color=color, connectionstyle=f"arc3,rad={rad}", zorder=1,
        )
    )


def figure_architecture() -> None:
    fig, ax = plt.subplots(figsize=(15.2, 7.8))
    ax.set_xlim(0, 16.2)
    ax.set_ylim(0, 9.0)
    ax.axis("off")
    ax.text(0.4, 8.62, "OpenPose BODY_25 : une architecture à deux branches", fontsize=21, fontweight="bold", va="top")
    ax.text(
        0.4, 8.08,
        "Des features partagées, un raffinement itératif et une sortie unique pour toutes les personnes de l'image.",
        fontsize=11.2, color=MUTED, va="top",
    )

    # Entrée et encodeur
    rounded_box(ax, (0.4, 3.32), 2.05, 1.65, "#FFFFFF", GRID)
    ax.text(1.425, 4.48, "Image d'entrée", ha="center", fontsize=11.5, fontweight="bold")
    ax.text(1.425, 4.03, "RGB redimensionnée\nH × W, ratio conservé", ha="center", va="center", fontsize=9.4, color=MUTED)
    arrow(ax, (2.5, 4.15), (3.08, 4.15))

    rounded_box(ax, (3.12, 3.01), 2.62, 2.26, INK, INK)
    ax.text(4.43, 4.72, "VGG-19", ha="center", color="#FFF7EA", fontsize=15, fontweight="bold")
    ax.text(4.43, 4.29, "couches convolutives\npartagées", ha="center", va="center", color="#E7EEF0", fontsize=9.5)
    ax.text(4.43, 3.42, "features multi-échelles", ha="center", color="#F4C7A8", fontsize=8.8, style="italic")

    # Branches
    rounded_box(ax, (6.4, 5.15), 7.35, 1.85, "#E9F3F2", TEAL, linewidth=1.4)
    ax.text(6.66, 6.66, "Branche A — cartes de chaleur", fontsize=12, fontweight="bold", color=TEAL)
    ax.text(13.48, 6.66, "26 canaux", fontsize=10, color=TEAL, fontweight="bold", ha="right")
    ax.text(6.66, 6.24, "25 points BODY_25 + 1 canal auxiliaire", fontsize=9.6, color=INK)
    for k in range(4):
        x = 7.55 + k * 1.55
        rounded_box(ax, (x, 5.43), 0.95, 0.42, "#FFFFFF", TEAL, radius=0.12, linewidth=0.8, zorder=3)
        ax.text(x + 0.475, 5.64, f"S{k + 1}", ha="center", va="center", fontsize=8.5, fontweight="bold", color=TEAL, zorder=4)
        if k < 3:
            arrow(ax, (x + 0.98, 5.64), (x + 1.52, 5.64), color=TEAL, lw=1.1)

    rounded_box(ax, (6.4, 2.12), 7.35, 1.85, "#FFF0E8", CORAL, linewidth=1.4)
    ax.text(6.66, 3.63, "Branche B — Part Affinity Fields", fontsize=12, fontweight="bold", color=CORAL)
    ax.text(13.48, 3.63, "52 canaux", fontsize=10, color=CORAL, fontweight="bold", ha="right")
    ax.text(6.66, 3.21, "26 membres × 2 composantes vectorielles (x, y)", fontsize=9.6, color=INK)
    for k in range(4):
        x = 7.55 + k * 1.55
        rounded_box(ax, (x, 2.40), 0.95, 0.42, "#FFFFFF", CORAL, radius=0.12, linewidth=0.8, zorder=3)
        ax.text(x + 0.475, 2.61, f"S{k + 1}", ha="center", va="center", fontsize=8.5, fontweight="bold", color=CORAL, zorder=4)
        if k < 3:
            arrow(ax, (x + 0.98, 2.61), (x + 1.52, 2.61), color=CORAL, lw=1.1)

    arrow(ax, (5.78, 4.33), (6.36, 5.76), color=TEAL, rad=-0.12)
    arrow(ax, (5.78, 3.95), (6.36, 3.06), color=CORAL, rad=0.12)
    # Sortie
    arrow(ax, (13.8, 5.45), (14.35, 4.66), color=INK, rad=-0.12)
    arrow(ax, (13.8, 3.02), (14.35, 3.72), color=INK, rad=0.12)
    rounded_box(ax, (14.4, 2.87), 1.55, 1.94, INK, INK)
    ax.text(15.175, 4.40, "Sortie", ha="center", color="#FFF7EA", fontsize=12, fontweight="bold")
    ax.text(15.175, 3.86, "78 canaux\n25 cartes\n52 PAF\n1 canal aux.", ha="center", va="center", color="#E7EEF0", fontsize=9.2, linespacing=1.45)

    ax.text(0.42, 1.60, "Entraînement", fontsize=9.5, fontweight="bold", color=INK)
    ax.text(
        0.42, 1.25,
        "Supervision intermédiaire des deux branches à chaque étage (pertes L2 masquées), puis optimisation conjointe.",
        fontsize=9.3, color=MUTED, va="top",
    )
    ax.text(0.42, 0.76, "Inférence", fontsize=9.5, fontweight="bold", color=INK)
    ax.text(
        0.42, 0.42,
        "Une passe avant, puis décodage des PAF et appariement glouton : le nombre de personnes n'est pas fixé au départ.",
        fontsize=9.3, color=MUTED, va="top",
    )
    ax.text(
        16.0, 7.82,
        "Schéma simplifié d'après Cao et al. (2019) et le prototxt BODY_25 fourni.",
        fontsize=8.5, color=MUTED, ha="right", va="top", style="italic",
    )
    save(fig, "architecture_openpose.png", dpi=170)


def figure_pipeline() -> None:
    steps = [
        ("01", "Image", "JPG / PNG\nou trame vidéo"),
        ("02", "Prétraitement", "BGR → blob\nratio conservé"),
        ("03", "Réseau OpenPose", "VGG-19 partagé\n2 branches, 4 étages"),
        ("04", "Cartes + PAF", "25 points candidats\n26 champs vectoriels"),
        ("05", "Appariement", "Intégration PAF\nbiparti glouton"),
        ("06", "Squelettes", "Composantes connexes\n1 pose par personne"),
        ("07", "Posture & JSON", "Angles, inclinaisons\nJSON, CSV, image"),
    ]
    fig, ax = plt.subplots(figsize=(16.2, 4.65))
    ax.set_xlim(0, 16.1)
    ax.set_ylim(0, 4.65)
    ax.axis("off")
    ax.text(0.25, 4.36, "Chaîne de traitement PoseVision", fontsize=18, fontweight="bold", va="top")
    ax.text(
        0.25, 3.91,
        "Une inférence unique pour toutes les personnes, puis un décodage structuré et traçable.",
        fontsize=10.2, color=MUTED, va="top",
    )
    colors = [INK, SKY, TEAL, PLUM, CORAL, GOLD, "#2D6A4F"]
    for i, (num, title, sub) in enumerate(steps):
        x = 0.28 + i * 2.25
        rounded_box(ax, (x, 1.36), 1.98, 1.98, "#FFFFFF", GRID, radius=0.17)
        ax.add_patch(plt.Circle((x + 0.36, 3.02), 0.19, color=colors[i], zorder=4))
        ax.text(x + 0.36, 3.02, num, ha="center", va="center", color="white", fontsize=8.3, fontweight="bold", zorder=5)
        ax.text(x + 0.20, 2.60, title, fontsize=10.2, fontweight="bold", va="center")
        ax.text(x + 0.20, 2.02, sub, fontsize=8.9, color=MUTED, va="center", linespacing=1.45)
        if i < len(steps) - 1:
            arrow(ax, (x + 2.01, 2.35), (x + 2.21, 2.35), color=MUTED, lw=1.3)
    ax.plot([0.4, 15.75], [0.90, 0.90], color=GRID, linewidth=1)
    ax.text(0.4, 0.57, "Entrées", fontsize=8.7, color=TEAL, fontweight="bold")
    ax.text(2.65, 0.57, "Traitement", fontsize=8.7, color=CORAL, fontweight="bold")
    ax.text(6.15, 0.57, "Décodage", fontsize=8.7, color=PLUM, fontweight="bold")
    ax.text(10.3, 0.57, "Exploitation", fontsize=8.7, color=TEAL, fontweight="bold")
    ax.text(15.9, 0.57, "Code : src/engine.py · src/angles.py", fontsize=8.4, color=MUTED, ha="right")
    save(fig, "pipeline_posevision.png", dpi=160)


def figure_skeleton() -> None:
    engine = OpenPoseBODY25()
    result = engine.infer(cv2.imread(str(ROOT / "data" / "samples" / "opencv_pose.png")))
    k = result.best_person().keypoints.copy()
    # Normalisation pour unecomposition lisible, indépendante de la résolution source.
    k[:, 0] = (k[:, 0] - k[:, 0].min()) / (k[:, 0].max() - k[:, 0].min()) * 0.58
    k[:, 1] = (k[:, 1] - k[:, 1].min()) / (k[:, 1].max() - k[:, 1].min()) * 0.79 + 0.14

    fig, ax = plt.subplots(figsize=(11.4, 8.2))
    ax.set_xlim(-0.06, 1.13)
    ax.set_ylim(1.17, -0.06)
    ax.axis("off")
    ax.text(-0.05, -0.035, "BODY_25 : 25 points, 26 membres", fontsize=19, fontweight="bold", va="top")
    ax.text(-0.05, 0.045, "Les couleurs distinguent le côté gauche du sujet, le côté droit, l'axe central, le visage et les pieds.",
            fontsize=9.6, color=MUTED, va="top")

    # Liens
    for a, b in RENDER_PAIRS:
        group = PART_GROUPS[b] if PART_GROUPS[b] not in ("center", "face") else PART_GROUPS[a]
        if PART_GROUPS[a] == "feet_left" or PART_GROUPS[b] == "feet_left":
            group = "feet_left"
        if PART_GROUPS[a] == "feet_right" or PART_GROUPS[b] == "feet_right":
            group = "feet_right"
        bgr = GROUP_COLORS_BGR[group]
        rgb = (bgr[2] / 255, bgr[1] / 255, bgr[0] / 255)
        ax.plot([k[a, 0], k[b, 0]], [k[a, 1], k[b, 1]], color=rgb, linewidth=5.2, solid_capstyle="round", zorder=2)
    # Points et identifiants
    for idx in range(25):
        bgr = GROUP_COLORS_BGR[PART_GROUPS[idx]]
        rgb = (bgr[2] / 255, bgr[1] / 255, bgr[0] / 255)
        ax.scatter([k[idx, 0]], [k[idx, 1]], s=160, facecolor=rgb, edgecolor=BG, linewidth=2.0, zorder=4)
        ax.text(k[idx, 0] + 0.022, k[idx, 1] - 0.014, str(idx), fontsize=7.8, fontweight="bold", color=INK, zorder=5,
                bbox=dict(boxstyle="round,pad=0.16", facecolor=BG, edgecolor="none", alpha=0.86))

    # Légende à droite
    ax.text(0.66, 0.135, "Familles de points", fontsize=11, fontweight="bold")
    legend = [
        ("center", "Axe central", "Cou (1), bassin (8)"),
        ("face", "Visage", "Nez (0), yeux (15–16),\noreilles (17–18)"),
        ("right", "Côté droit du sujet", "Épaule (2), coude (3),\npoignet (4), hanche (9),\ngenou (10), cheville (11)"),
        ("left", "Côté gauche du sujet", "Épaule (5), coude (6),\npoignet (7), hanche (12),\ngenou (13), cheville (14)"),
        ("feet_right", "Pieds", "Orteils et talons (19–24)"),
    ]
    y_positions = {
        "center": 0.265,
        "face": 0.395,
        "right": 0.575,
        "left": 0.805,
        "feet_right": 0.995,
    }
    for group, title, text in legend:
        y = y_positions[group]
        bgr = GROUP_COLORS_BGR[group]
        rgb = (bgr[2] / 255, bgr[1] / 255, bgr[0] / 255)
        ax.scatter([0.685], [y], s=100, facecolor=rgb, edgecolor="white", linewidth=1.2, zorder=3)
        ax.text(0.725, y - 0.005, title, fontsize=10, fontweight="bold", va="center")
        ax.text(0.725, y + 0.045, text, fontsize=8.6, color=MUTED, va="top", linespacing=1.32)
    ax.text(1.11, 1.145, "Les numéros renvoient au tableau de l'annexe A.", fontsize=8.3, color=MUTED, style="italic", ha="right")
    save(fig, "squelette_body25.png", dpi=170)


def load_results() -> tuple[dict[str, Any], pd.DataFrame, pd.DataFrame]:
    metrics = json.loads((METRICS / "metrics.json").read_text(encoding="utf-8"))
    per_image = pd.read_csv(METRICS / "metrics_per_image.csv")
    per_keypoint = pd.read_csv(METRICS / "metrics_per_keypoint.csv")
    return metrics, per_image, per_keypoint


def figure_pck_per_keypoint(per_keypoint: pd.DataFrame, overall: float) -> None:
    data = per_keypoint.sort_values("taux_reussite_10")
    labels = [f"{name}  ({int(n)})" for name, n in zip(data["point"], data["n_annotes"])]
    values = data["taux_reussite_10"].values * 100
    fig, ax = plt.subplots(figsize=(11.8, 7.0))
    colors = [TEAL if value >= overall * 100 else CORAL for value in values]
    bars = ax.barh(np.arange(len(data)), values, color=colors, height=0.72, alpha=0.95)
    ax.set_yticks(np.arange(len(data)))
    ax.set_yticklabels(labels, fontsize=9.2)
    ax.set_xlim(0, 108)
    ax.set_xlabel("PCK @ 0,10 — taux de réussite (%)")
    ax.axvline(overall * 100, color=INK, linestyle=(0, (4, 3)), linewidth=1.1)
    ax.text(overall * 100 + 1.3, len(data) - 0.25, f"Moyenne : {overall * 100:.1f} %", color=INK, fontsize=9, va="top")
    for bar, value in zip(bars, values):
        ax.text(value + 1.2, bar.get_y() + bar.get_height() / 2, f"{value:.0f} %", va="center", fontsize=8.8, color=INK)
    ax.set_title("PCK @ 0,10 par point clé", loc="left", pad=28)
    ax.text(0, 1.015, "Le nombre entre parenthèses est le nombre d'annotations évaluées. Tolérance : 10 % de la diagonale de la boîte.",
            transform=ax.transAxes, fontsize=9.2, color=MUTED)
    ax.xaxis.grid(True)
    ax.set_axisbelow(True)
    ax.spines["left"].set_visible(False)
    ax.tick_params(axis="y", length=0)
    save(fig, "pck_par_point.png", dpi=170)


def figure_pck_curve(per_image: pd.DataFrame, overall: float) -> None:
    thresholds = np.array([0.025, 0.05, 0.075, 0.10, 0.125, 0.15, 0.175, 0.20, 0.25])
    curves = []
    for threshold in thresholds:
        hits = []
        for _, row in per_image.iterrows():
            errors = ast.literal_eval(row["normalized_errors"])
            valid_count = int(row["joints_gt"])
            hit_count = sum(err is not None and err <= threshold for err in errors)
            hits.append(hit_count / max(valid_count, 1))
        curves.append(hits)
    means = np.mean(curves, axis=1) * 100
    lows, highs = [], []
    for hits in curves:
        lo, hi = bootstrap_ci(hits, seed=2026)
        lows.append(lo * 100)
        highs.append(hi * 100)

    fig, ax = plt.subplots(figsize=(8.8, 5.9))
    ax.fill_between(thresholds * 100, lows, highs, color=TEAL, alpha=0.16, linewidth=0, label="IC 95 % (bootstrap)")
    ax.plot(thresholds * 100, means, color=TEAL, linewidth=2.8, marker="o", markersize=5, label="PCK moyen")
    ax.axvline(10, color=CORAL, linestyle="--", linewidth=1.2)
    ax.scatter([10], [overall * 100], color=CORAL, s=75, zorder=4)
    ax.annotate(
        f"Seuil principal\nPCK = {overall * 100:.1f} %",
        xy=(10, overall * 100), xytext=(12.3, overall * 100 - 11),
        fontsize=9.2, color=INK, arrowprops=dict(arrowstyle="-", color=CORAL, lw=1.0),
    )
    ax.set_xlabel("Tolérance (en % de la diagonale de la boîte englobante)")
    ax.set_ylabel("PCK moyen (%)")
    ax.set_title("Sensibilité du PCK à la tolérance", loc="left", pad=26)
    ax.text(0, 1.015, "24 images, 342 annotations de points ; l'intervalle traduit la variabilité entre images.",
            transform=ax.transAxes, fontsize=9.1, color=MUTED)
    ax.set_xlim(2, 26)
    ax.set_ylim(45, 100)
    ax.grid(True, axis="both")
    ax.legend(loc="lower right")
    save(fig, "pck_courbe.png", dpi=170)


def figure_oks_distribution(per_image: pd.DataFrame, overall: float) -> None:
    fig, ax = plt.subplots(figsize=(9.2, 5.5))
    order = ["grande", "moyenne", "petite"]
    rng = np.random.default_rng(14)
    for pos, stratum in enumerate(order):
        values = per_image.loc[per_image["stratum"] == stratum, "oks"].values
        jitter = rng.uniform(-0.11, 0.11, len(values))
        ax.boxplot(
            values, positions=[pos], widths=0.45, showfliers=False, patch_artist=True,
            boxprops=dict(facecolor="#FFFFFF", edgecolor=GRID, linewidth=1.0),
            medianprops=dict(color=INK, linewidth=1.5),
            whiskerprops=dict(color=GRID), capprops=dict(color=GRID),
        )
        ax.scatter(np.full(len(values), pos) + jitter, values, s=58, color=STRATUM_COLORS[stratum],
                   edgecolor=BG, linewidth=1.0, zorder=4, alpha=0.92)
        ax.text(pos, 1.035, f"moyenne {values.mean():.3f}", ha="center", fontsize=9.2, color=INK, fontweight="bold")
    ax.axhline(overall, color=CORAL, linestyle="--", linewidth=1.2, label=f"Moyenne globale : {overall:.3f}")
    ax.set_xticks(range(3))
    ax.set_xticklabels(["Grande\n(surface ≥ 30 %)", "Moyenne\n(12–30 %)", "Petite\n(4–12 %)"])
    ax.set_ylabel("OKS (0 = échec, 1 = superposition parfaite)")
    ax.set_ylim(-0.04, 1.10)
    ax.set_title("Distribution de l'OKS par strate de surface", loc="left", pad=26)
    ax.text(0, 1.015, "Chaque point est une image (8 par strate). La boîte montre médiane et quartiles.",
            transform=ax.transAxes, fontsize=9.1, color=MUTED)
    ax.legend(loc="lower right")
    ax.yaxis.grid(True)
    ax.set_axisbelow(True)
    save(fig, "oks_distribution.png", dpi=170)


def figure_strata(per_image: pd.DataFrame) -> None:
    stats = per_image.groupby("stratum")[["oks", "pck_10"]].mean().reindex(["grande", "moyenne", "petite"])
    fig, ax = plt.subplots(figsize=(8.6, 5.0))
    x = np.arange(3)
    width = 0.34
    b1 = ax.bar(x - width / 2, stats["oks"], width, color=INK, label="OKS moyen")
    b2 = ax.bar(x + width / 2, stats["pck_10"], width, color=CORAL, label="PCK @ 0,10")
    for bars in (b1, b2):
        for bar in bars:
            ax.text(bar.get_x() + bar.get_width() / 2, bar.get_height() + 0.018, f"{bar.get_height():.3f}",
                    ha="center", fontsize=9.2, color=INK)
    ax.set_xticks(x)
    ax.set_xticklabels(["Grande", "Moyenne", "Petite"])
    ax.set_ylim(0, 1.0)
    ax.set_ylabel("Score moyen")
    ax.set_xlabel("Strate de surface relative de la personne")
    ax.set_title("Précision par strate", loc="left", pad=25)
    ax.text(0, 1.015, "Huit images par strate ; les écarts ne sont pas testés statistiquement.", transform=ax.transAxes, fontsize=9.1, color=MUTED)
    ax.legend(loc="lower center", ncol=2, bbox_to_anchor=(0.5, -0.31))
    ax.yaxis.grid(True)
    ax.set_axisbelow(True)
    save(fig, "strates_pck_oks.png", dpi=170)


def figure_resolution() -> None:
    data = pd.read_csv(METRICS / "resolution_results.csv")
    fig, axes = plt.subplots(1, 2, figsize=(12.6, 5.0), gridspec_kw={"wspace": 0.28})
    ax = axes[0]
    ax.plot(data["resolution"], data["oks_moyen"], color=INK, marker="o", linewidth=2.3, label="OKS moyen")
    ax.plot(data["resolution"], data["pck_10"], color=CORAL, marker="s", linewidth=2.3, label="PCK @ 0,10")
    ax.set_xticks(data["resolution"])
    ax.set_ylim(0.75, 0.90)
    ax.set_xlabel("Hauteur d'entrée du réseau (px)")
    ax.set_ylabel("Score moyen")
    ax.set_title("Précision selon la résolution", loc="left", pad=22)
    ax.text(0, 1.015, "Sous-ensemble de 8 images, une inférence par réglage.", transform=ax.transAxes, fontsize=8.9, color=MUTED)
    ax.grid(True)
    ax.legend(loc="lower right")
    for x, y_ok in zip(data["resolution"], data["oks_moyen"]):
        ax.annotate(f"{y_ok:.3f}", (x, y_ok), xytext=(0, 8), textcoords="offset points", ha="center", fontsize=8.2, color=INK)

    ax = axes[1]
    bars = ax.bar(data["resolution"].astype(str), data["latence_totale_mediane_ms"], color=TEAL, width=0.62)
    for bar, ms in zip(bars, data["latence_totale_mediane_ms"]):
        ax.text(bar.get_x() + bar.get_width() / 2, bar.get_height() + 25, f"{ms:.0f} ms", ha="center", fontsize=8.7, color=INK)
    ax.set_xlabel("Hauteur d'entrée du réseau (px)")
    ax.set_ylabel("Latence totale médiane (ms)")
    ax.set_title("Coût calculatoire", loc="left", pad=22)
    ax.text(0, 1.015, "CPU Intel i7-10750H, 12 threads logiques, une image à la fois.", transform=ax.transAxes, fontsize=8.9, color=MUTED)
    ax.set_ylim(0, data["latence_totale_mediane_ms"].max() * 1.18)
    ax.yaxis.grid(True)
    ax.set_axisbelow(True)
    save(fig, "resolution_tradeoff.png", dpi=170)


def figure_confidence(per_image: pd.DataFrame) -> None:
    fig, ax = plt.subplots(figsize=(8.8, 5.4))
    for stratum in ("grande", "moyenne", "petite"):
        subset = per_image[per_image["stratum"] == stratum]
        ax.scatter(subset["matched_mean_confidence"], subset["oks"], s=68, color=STRATUM_COLORS[stratum],
                   edgecolor=BG, linewidth=1.0, label=stratum, alpha=0.95, zorder=4)
    rho, p_value = spearmanr(per_image["matched_mean_confidence"], per_image["oks"])
    ax.set_xlabel("Confiance moyenne de la personne retenue")
    ax.set_ylabel("OKS")
    ax.set_xlim(0.25, 0.86)
    ax.set_ylim(-0.06, 1.04)
    ax.set_title("Confiance du modèle et qualité de la pose", loc="left", pad=27)
    ax.text(0, 1.015, f"Corrélation de Spearman ρ = {rho:.2f} (p = {p_value:.3f}, n = 24). Signal modéré, non calibré.",
            transform=ax.transAxes, fontsize=9.1, color=MUTED)
    ax.grid(True)
    ax.legend(title="Strate", loc="lower right")
    save(fig, "confiance_oks.png", dpi=170)


def figure_qualitative(per_image: pd.DataFrame) -> None:
    by_file = per_image.set_index("file_name")
    cases = [
        ("outputs/examples/eval/01_000000551215.jpg", "Succès — tennis",
         f"OKS {by_file.loc['000000551215.jpg', 'oks']:.2f} · PCK@0,1 {by_file.loc['000000551215.jpg', 'pck_10'] * 100:.0f} %"),
        ("outputs/examples/eval/04_000000439773.jpg", "Occultation et posture allongée",
         f"OKS {by_file.loc['000000439773.jpg', 'oks']:.2f} · PCK@0,1 {by_file.loc['000000439773.jpg', 'pck_10'] * 100:.0f} %"),
        ("outputs/examples/eval/10_000000451155.jpg", "Contre-jour extrême",
         f"OKS {by_file.loc['000000451155.jpg', 'oks']:.2f} · aucune pose stable"),
        ("outputs/examples/gallery/000000548339_pose.jpg", "Multi-personnes — baseball",
         "6 squelettes détectés, dont des fragments chez les spectateurs"),
    ]
    fig, axes = plt.subplots(2, 2, figsize=(12.4, 9.6))
    for ax, (relative, title, caption) in zip(axes.ravel(), cases):
        image = cv2.imread(str(ROOT / relative))
        ax.imshow(cv2.cvtColor(image, cv2.COLOR_BGR2RGB))
        ax.set_title(title, loc="left", fontsize=11.5, fontweight="bold", pad=7)
        ax.text(0, -0.035, caption, transform=ax.transAxes, fontsize=9.3, color=MUTED, va="top")
        ax.set_xticks([])
        ax.set_yticks([])
        for spine in ax.spines.values():
            spine.set_color(GRID)
    fig.suptitle("Lecture qualitative : ce que le score ne raconte pas", x=0.028, y=1.025, ha="left", fontsize=17, fontweight="bold")
    fig.text(0.028, 0.995, "Les cas faciles, dégradés et faux positifs doivent être lus ensemble ; un score agrégé masque ces régimes.",
             fontsize=9.8, color=MUTED, va="top")
    fig.tight_layout(rect=(0, 0, 1, 0.965), h_pad=2.3, w_pad=1.2)
    save(fig, "qualitatif_4.png", dpi=160)


def figure_teaser() -> None:
    paths = [
        ROOT / "outputs/examples/eval/01_000000551215.jpg",
        ROOT / "outputs/examples/gallery/000000548339_pose.jpg",
        ROOT / "outputs/examples/gallery/000000402720_pose.jpg",
    ]
    fig = plt.figure(figsize=(15.2, 7.4), facecolor=INK)
    fig.text(0.035, 0.925, "PoseVision", fontsize=37, fontweight="bold", color="#FFF6E8", family="DejaVu Serif")
    fig.text(0.355, 0.935, "OpenPose BODY_25 · Vision artificielle · IA & Big Data", fontsize=12, color="#E9C5AB")
    fig.text(0.035, 0.858, "25 points clés, une seule passe, plusieurs personnes.", fontsize=15, color="#DDE7EA")
    for i, path in enumerate(paths):
        ax = fig.add_axes([0.035 + i * 0.318, 0.075, 0.295, 0.70])
        image = cv2.imread(str(path))
        ax.imshow(cv2.cvtColor(image, cv2.COLOR_BGR2RGB))
        ax.set_xticks([])
        ax.set_yticks([])
        for spine in ax.spines.values():
            spine.set_visible(False)
    fig.text(0.965, 0.035, "Démonstration locale — prédictions du modèle pré-entraîné, sans entraînement supplémentaire.",
             fontsize=8.5, color="#AFC0C8", ha="right")
    save(fig, "teaser.png", dpi=150)


def figure_big_data() -> None:
    fig, ax = plt.subplots(figsize=(15.2, 8.2))
    ax.set_xlim(0, 16.1)
    ax.set_ylim(0, 9.6)
    ax.axis("off")
    ax.text(0.35, 9.23, "Cible industrielle : de la vidéo à la décision, avec OpenPose comme service de vision",
            fontsize=18.5, fontweight="bold", va="top")
    ax.text(0.35, 8.71, "Architecture logique proposée pour un déploiement IA & Big Data. Aucun composant n'est déployé dans le prototype local.",
            fontsize=10.2, color=MUTED, va="top")
    lanes = [
        ("1 · Collecte", 0.33, "#E5F1F5"),
        ("2 · Stockage", 3.37, "#FFF1E7"),
        ("3 · Traitement", 6.41, "#EAF3EC"),
        ("4 · Exploitation", 9.45, "#F2ECF7"),
        ("5 · Gouvernance", 12.49, "#F4EFE5"),
    ]
    lane_bottom, lane_top = 1.42, 7.90
    for title, x, color in lanes:
        rounded_box(ax, (x, lane_bottom), 2.95, lane_top - lane_bottom, color, GRID, radius=0.16, linewidth=0.9)
        ax.text(x + 0.18, 7.62, title, fontsize=10.9, fontweight="bold", color=INK, va="top")

    card_y = (5.86, 3.93, 2.00)
    card_h = 1.26

    def add_cards(column: int, cards: list[tuple[str, str]]) -> None:
        x = 0.50 + column * 3.04
        for y, (title, sub) in zip(card_y, cards):
            rounded_box(ax, (x, y), 2.60, card_h, "#FFFFFF", GRID, radius=0.12)
            ax.text(x + 0.15, y + 0.89, title, fontsize=8.6, fontweight="bold")
            ax.text(x + 0.15, y + 0.37, sub, fontsize=8.0, color=MUTED, linespacing=1.35, va="center")
        center_x = x + 1.30
        arrow(ax, (center_x, card_y[0] - 0.02), (center_x, card_y[1] + card_h + 0.02), color=MUTED, lw=1.2)
        arrow(ax, (center_x, card_y[1] - 0.02), (center_x, card_y[2] + card_h + 0.02), color=MUTED, lw=1.2)

    add_cards(0, [
        ("Caméras / fichiers", "RTSP, MP4, images\nflux temps réel ou lot"),
        ("Kafka", "ingestion par événements\npartitions, rétention"),
        ("Contrôle d'accès", "consentement, finalité\nanonymisation si besoin"),
    ])
    add_cards(1, [
        ("Stockage objet (S3 / MinIO)", "images, vignettes, JSON\nbrut → transformé → agrégé"),
        ("Delta Lake / Parquet", "tables partitionnées par date,\nsite et modèle"),
        ("Registre de modèles", "poids versionnés, licence,\nempreinte SHA-256"),
    ])
    add_cards(2, [
        ("Orchestration — Airflow", "DAG batch, reprises,\nbackfill et alertes"),
        ("Workers OpenPose GPU", "conteneurs, lots optimisés,\nfiles de tâches"),
        ("Spark / SQL", "agrégats, séries temporelles,\ndétection de dérives"),
    ])
    add_cards(3, [
        ("API FastAPI / gRPC", "service d'inférence\nou lecture des résultats"),
        ("Tableaux de bord", "qualité, latence,\ncouverture, alertes métier"),
        ("Applications", "sport, ergonomie, animation,\nrecherche — usages validés"),
    ])
    add_cards(4, [
        ("Sécurité & vie privée", "chiffrement, IAM, minimisation,\nrétention et effacement"),
        ("Observabilité", "Prometheus / Grafana,\njournaux d'audit, traces"),
        ("Qualité & conformité", "jeu de référence, revue humaine,\nbiais, documentation"),
    ])

    # Flux entre les colonnes (une flèche par interface).
    for left_x, right_x, y in ((2.95, 3.36, 6.48), (5.99, 6.40, 4.55), (9.03, 9.44, 6.48), (12.07, 12.48, 4.55)):
        arrow(ax, (left_x, y), (right_x, y), color=INK, lw=1.25)

    # Bottom principles
    ax.text(0.35, 1.00, "Principe directeur :", fontsize=9.4, fontweight="bold")
    ax.text(2.52, 1.00,
            "séparer le stockage des images, le calcul GPU et la consommation des résultats ; "
            "versionner les modèles et mesurer la qualité sur un jeu de référence à chaque changement.",
            fontsize=8.8, color=MUTED)
    save(fig, "architecture_big_data.png", dpi=165)


def main() -> None:
    setup_style()
    metrics, per_image, per_keypoint = load_results()
    aggregate = metrics["agregat"]
    figure_architecture()
    figure_pipeline()
    figure_skeleton()
    figure_pck_per_keypoint(per_keypoint, aggregate["pck_10"])
    figure_pck_curve(per_image, aggregate["pck_10"])
    figure_oks_distribution(per_image, aggregate["oks_moyen"])
    figure_strata(per_image)
    figure_resolution()
    figure_confidence(per_image)
    figure_qualitative(per_image)
    figure_teaser()
    figure_big_data()


if __name__ == "__main__":
    main()
