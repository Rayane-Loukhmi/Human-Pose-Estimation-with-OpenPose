"""Normalisation géométrique des 33 points MediaPipe pour la classification."""

from __future__ import annotations

import numpy as np

FEATURE_VERSION = "mp33-world-hip-torso-v1"
LEFT_HIP, RIGHT_HIP = 23, 24
LEFT_SHOULDER, RIGHT_SHOULDER = 11, 12


def normalized_feature_names() -> list[str]:
    names: list[str] = []
    for idx in range(33):
        for axis in ("x", "y", "z"):
            names.append(f"p{idx:02d}_{axis}")
    return names


def normalize_world_landmarks(world_landmarks: np.ndarray) -> np.ndarray:
    """Centre sur le bassin et normalise par la longueur du tronc.

    Args:
        world_landmarks: tableau (33, 3+) issu de MediaPipe Pose. Seules les
            coordonnées x, y, z sont utilisées.

    Returns:
        Vecteur de 99 valeurs (33 × 3), indépendant de la position et de la
        taille apparente de la personne. La coordonnée y reste orientée vers
        le bas de l'image (comme dans MediaPipe).
    """
    world = np.asarray(world_landmarks, dtype=np.float32)
    if world.ndim != 2 or world.shape[0] != 33 or world.shape[1] < 3:
        raise ValueError(f"Coordonnées attendues (33, 3) ; reçu {world.shape}")
    if not np.isfinite(world[:, :3]).all():
        raise ValueError("Coordonnées non finies.")
    xyz = world[:, :3].astype(np.float32)
    hip_center = (xyz[LEFT_HIP] + xyz[RIGHT_HIP]) / 2.0
    centered = xyz - hip_center
    shoulder_center = (xyz[LEFT_SHOULDER] + xyz[RIGHT_SHOULDER]) / 2.0
    torso_length = float(np.linalg.norm(shoulder_center - hip_center))
    shoulder_width = float(np.linalg.norm(xyz[LEFT_SHOULDER] - xyz[RIGHT_SHOULDER]))
    scale = torso_length if torso_length > 0.05 else shoulder_width
    if not np.isfinite(scale) or scale < 0.05:
        raise ValueError("Échelle du squelette insuffisante pour normaliser.")
    return (centered / scale).reshape(-1)


def engineered_geometry(feature_99: np.ndarray) -> dict[str, float]:
    """Quelques indicateurs lisibles dérivés du vecteur normalisé (pour l'interface)."""
    pts = np.asarray(feature_99, dtype=float).reshape(33, 3)
    def angle(a: int, b: int, c: int) -> float:
        v1 = pts[a] - pts[b]
        v2 = pts[c] - pts[b]
        denom = np.linalg.norm(v1) * np.linalg.norm(v2)
        if denom < 1e-8:
            return float("nan")
        return float(np.degrees(np.arccos(np.clip(np.dot(v1, v2) / denom, -1.0, 1.0))))
    neck = (pts[LEFT_SHOULDER] + pts[RIGHT_SHOULDER]) / 2.0
    hip = (pts[LEFT_HIP] + pts[RIGHT_HIP]) / 2.0
    wrists_above_shoulders = bool(pts[15, 1] < pts[11, 1] and pts[16, 1] < pts[12, 1])
    wrists_above_head = bool(pts[15, 1] < pts[0, 1] and pts[16, 1] < pts[0, 1])
    return {
        "elbow_left_deg": round(angle(11, 13, 15), 1),
        "elbow_right_deg": round(angle(12, 14, 16), 1),
        "knee_left_deg": round(angle(23, 25, 27), 1),
        "knee_right_deg": round(angle(24, 26, 28), 1),
        "torso_vertical_offset": round(float(np.linalg.norm(neck[:2] - hip[:2])), 3),
        "wrists_above_shoulders": float(wrists_above_shoulders),
        "wrists_above_head": float(wrists_above_head),
    }
