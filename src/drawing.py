"""Rendu des squelettes, des cartes de chaleur et des PAF."""

from __future__ import annotations

import cv2
import numpy as np

from .body25 import (
    GROUP_COLORS_BGR,
    MODEL_PAF_ORDER,
    PAF_PAIRS,
    PART_COLORS_BGR,
    PART_GROUPS,
    PAIR_COLORS_BGR,
    RENDER_PAIRS,
)
from .engine import PoseResult


def _blend(image: np.ndarray, layer: np.ndarray, alpha: float) -> np.ndarray:
    return cv2.addWeighted(image, 1.0 - alpha, layer, alpha, 0.0)


def draw_pose(
    image_bgr: np.ndarray,
    result: PoseResult,
    min_confidence: float = 0.1,
    show_badge: bool = True,
    show_boxes: bool = False,
) -> np.ndarray:
    """Dessine les squelettes sur une copie de l'image (format BGR)."""
    canvas = image_bgr.copy()
    h, w = canvas.shape[:2]
    scale = max(0.75, min(2.6, min(h, w) / 720.0))
    line_width = max(2, int(round(3.2 * scale)))
    joint_radius = max(3, int(round(4.5 * scale)))

    line_layer = canvas.copy()
    line_mask = np.zeros((h, w), dtype=np.uint8)
    joint_layer = canvas.copy()
    joint_mask = np.zeros((h, w), dtype=np.uint8)

    for person_idx, person in enumerate(result.persons):
        k = person.keypoints
        for (a, b), color in zip(RENDER_PAIRS, PAIR_COLORS_BGR):
            conf = float(min(k[a, 2], k[b, 2]))
            if conf < min_confidence:
                continue
            pa = (int(round(k[a, 0])), int(round(k[a, 1])))
            pb = (int(round(k[b, 0])), int(round(k[b, 1])))
            thickness = max(2, int(round(line_width * (0.75 + 0.25 * min(conf, 1.0)))))
            cv2.line(line_layer, pa, pb, color, thickness, cv2.LINE_AA)
            cv2.line(line_mask, pa, pb, 255, thickness, cv2.LINE_AA)
        for part in range(25):
            conf = float(k[part, 2])
            if conf < min_confidence:
                continue
            center = (int(round(k[part, 0])), int(round(k[part, 1])))
            color = PART_COLORS_BGR[part]
            if part in (15, 16, 17, 18, 21, 24):
                radius = max(2, int(round(joint_radius * 0.75)))
            else:
                radius = joint_radius
            cv2.circle(joint_layer, center, radius, color, -1, cv2.LINE_AA)
            cv2.circle(joint_mask, center, radius, 255, -1, cv2.LINE_AA)
        if show_boxes and person.bbox is not None:
            x1, y1, x2, y2 = [int(round(v)) for v in person.bbox]
            cv2.rectangle(canvas, (x1, y1), (x2, y2), (232, 212, 152), max(1, line_width // 2))

    # Ombre portée douce puis tracés colorés, pour rester lisible sur tout fond.
    if line_mask.any():
        shadow = cv2.GaussianBlur(line_mask, (0, 0), sigmaX=3.0 * scale)
        canvas = _blend(canvas, np.zeros_like(canvas), 0.0)
        dark = np.zeros_like(canvas)
        canvas = np.where(shadow[..., None] > 18, _blend(canvas, dark, 0.36), canvas)
        canvas = np.where(line_mask[..., None] > 0, line_layer, canvas)
    if joint_mask.any():
        halo = cv2.GaussianBlur(joint_mask, (0, 0), sigmaX=2.2 * scale)
        canvas = np.where(halo[..., None] > 12, _blend(canvas, np.zeros_like(canvas), 0.22), canvas)
        canvas = np.where(joint_mask[..., None] > 0, joint_layer, canvas)

    if show_badge:
        count = len(result.persons)
        label = (
            f"PoseVision  |  OpenPose BODY_25  |  {count} personne"
            + ("s" if count > 1 else "")
        )
        font = cv2.FONT_HERSHEY_DUPLEX
        font_scale = max(0.42, min(0.72, w / 1350.0))
        thickness = 1
        (tw, th), baseline = cv2.getTextSize(label, font, font_scale, thickness)
        pad_x, pad_y = int(14 * scale), int(9 * scale)
        x1, y1 = int(18 * scale), int(18 * scale)
        x2, y2 = x1 + tw + 2 * pad_x, y1 + th + 2 * pad_y + baseline
        overlay = canvas.copy()
        cv2.rectangle(overlay, (x1, y1), (x2, y2), (23, 29, 38), -1, cv2.LINE_AA)
        canvas = _blend(canvas, overlay, 0.78)
        cv2.circle(canvas, (x1 + pad_x // 2 + 2, (y1 + y2) // 2), max(3, int(4 * scale)), (102, 209, 255), -1, cv2.LINE_AA)
        cv2.putText(
            canvas,
            label,
            (x1 + pad_x + int(7 * scale), y1 + pad_y + th),
            font,
            font_scale,
            (246, 246, 246),
            thickness,
            cv2.LINE_AA,
        )
    return canvas


def channel_grid(
    maps: list[tuple[str, np.ndarray]],
    cols: int = 4,
    cell_size: int = 240,
    cmap: str = "magma",
    value_range: tuple[float, float] | None = None,
) -> np.ndarray:
    """Assemble des cartes normalisées en grille RGB, avec titres discrets."""
    import matplotlib

    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    rows = int(np.ceil(len(maps) / cols))
    fig, axes = plt.subplots(rows, cols, figsize=(cols * cell_size / 100, rows * cell_size / 100), dpi=100)
    axes_flat = np.asarray(axes).reshape(-1)
    for ax in axes_flat:
        ax.axis("off")
    for ax, (title, field) in zip(axes_flat, maps):
        if value_range is None:
            vmin, vmax = float(np.min(field)), float(np.max(field))
        else:
            vmin, vmax = value_range
        if abs(vmax - vmin) < 1e-8:
            vmax = vmin + 1.0
        ax.imshow(field, cmap=cmap, vmin=vmin, vmax=vmax)
        ax.set_title(title, fontsize=11, loc="left", color="#16263D", fontweight="bold", pad=6)
    fig.patch.set_facecolor("#FAF7F0")
    fig.tight_layout(pad=0.9)
    fig.canvas.draw()
    rgba = np.asarray(fig.canvas.buffer_rgba())
    rgb = rgba[..., :3].copy()
    plt.close(fig)
    return rgb


def make_heatmap_figure(heatmaps: np.ndarray, pafs: np.ndarray) -> np.ndarray:
    """Cartes de chaleur de quatre points et champs PAF de quatre membres.

    La couleur des flèches encode l'orientation du vecteur ; leur longueur et
    l'intensité du fond encodent sa norme. Les canaux PAF sont sélectionnés via
    la permutation propre au modèle Caffe BODY_25.
    """
    import matplotlib

    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    from matplotlib.colors import Normalize

    plt.rcParams["font.family"] = "DejaVu Sans"
    parts = (0, 5, 8, 13)
    point_names = ("Nez", "Épaule gauche", "Bassin", "Genou gauche")
    limb_pairs = ((2, 3), (1, 8), (12, 13), (13, 14))
    limb_names = (
        "Bras droit\népaule → coude",
        "Tronc\ncou → bassin",
        "Cuisse gauche\nhanche → genou",
        "Jambe gauche\ngenou → cheville",
    )
    fig, axes = plt.subplots(2, 4, figsize=(12.4, 6.8), dpi=150, facecolor="#FAF7F0")
    fig.text(0.04, 0.955, "Cartes de chaleur — points candidats", fontsize=14, fontweight="bold", color="#132238")
    fig.text(0.04, 0.475, "Part Affinity Fields — direction et intensité", fontsize=14, fontweight="bold", color="#132238")
    for col, (part, name) in enumerate(zip(parts, point_names)):
        ax = axes[0, col]
        field = heatmaps[part]
        ax.imshow(field, cmap="magma", vmin=0.0, vmax=max(1.0, float(field.max())))
        ax.set_title(name, loc="left", fontsize=10.5, color="#26374F", fontweight="bold", pad=6)
        ax.set_xticks([])
        ax.set_yticks([])
        for spine in ax.spines.values():
            spine.set_visible(False)
    for col, (pair, name) in enumerate(zip(limb_pairs, limb_names)):
        ax = axes[1, col]
        channel = MODEL_PAF_ORDER.index(PAF_PAIRS.index(pair))
        px, py = pafs[channel, 0], pafs[channel, 1]
        magnitude = np.hypot(px, py)
        ax.imshow(magnitude, cmap="Greys", alpha=0.18, vmin=0.0, vmax=max(0.6, float(magnitude.max())))
        step = 2
        yy, xx = np.mgrid[0 : magnitude.shape[0] : step, 0 : magnitude.shape[1] : step]
        u, v = px[::step, ::step], py[::step, ::step]
        mag = magnitude[::step, ::step]
        mask = mag > 0.08
        angles = (np.degrees(np.arctan2(v[mask], u[mask])) + 360.0) % 360.0
        ax.quiver(
            xx[mask], yy[mask], u[mask], v[mask], angles,
            cmap="hsv", norm=Normalize(0, 360), pivot="mid",
            scale=26, width=0.019, headwidth=3.2, headlength=4.0,
            edgecolor="none", alpha=0.95,
        )
        ax.set_title(name, loc="left", fontsize=9.5, color="#26374F", fontweight="bold", pad=5, linespacing=1.15)
        ax.set_xlim(-0.5, magnitude.shape[1] - 0.5)
        ax.set_ylim(magnitude.shape[0] - 0.5, -0.5)
        ax.set_xticks([])
        ax.set_yticks([])
        for spine in ax.spines.values():
            spine.set_color("#DDD4C5")
    fig.text(
        0.04, 0.024,
        "Chaque flèche représente le vecteur PAF local ; la teinte indique son orientation. "
        "Les cartes ont la résolution de sortie du réseau (1/8 de l'entrée).",
        fontsize=8.6, color="#6B756F",
    )
    fig.subplots_adjust(left=0.04, right=0.985, top=0.90, bottom=0.09, hspace=0.42, wspace=0.15)
    fig.canvas.draw()
    rgb = np.asarray(fig.canvas.buffer_rgba())[..., :3].copy()
    plt.close(fig)
    return rgb
