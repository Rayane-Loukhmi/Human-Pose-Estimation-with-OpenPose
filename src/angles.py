"""Indicateurs géométriques de posture dérivés d'une pose BODY_25."""

from __future__ import annotations

import math
from typing import Any

import numpy as np

from .engine import PersonPose


ANGLE_TRIPLES: tuple[tuple[str, str, int, int, int], ...] = (
    ("elbow_right", "Coude droit", 2, 3, 4),
    ("elbow_left", "Coude gauche", 5, 6, 7),
    ("knee_right", "Genou droit", 9, 10, 11),
    ("knee_left", "Genou gauche", 12, 13, 14),
    ("hip_right", "Hanche droite", 2, 9, 10),
    ("hip_left", "Hanche gauche", 5, 12, 13),
)


def _confidence_level(conf: float) -> str:
    if conf >= 0.7:
        return "fiable"
    if conf >= 0.4:
        return "modérée"
    return "faible"


def _status_from_thresholds(value: float, good: float, warning: float) -> str:
    if value <= good:
        return "aligné"
    if value <= warning:
        return "à surveiller"
    return "inclinaison marquée"


def angle_deg(a: np.ndarray, b: np.ndarray, c: np.ndarray) -> float:
    """Angle géométrique ABC en degrés, dans [0, 180]."""
    v1 = np.asarray(a[:2], dtype=float) - np.asarray(b[:2], dtype=float)
    v2 = np.asarray(c[:2], dtype=float) - np.asarray(b[:2], dtype=float)
    n1, n2 = float(np.linalg.norm(v1)), float(np.linalg.norm(v2))
    if n1 < 1e-6 or n2 < 1e-6:
        return float("nan")
    cosine = float(np.dot(v1, v2) / (n1 * n2))
    return math.degrees(math.acos(max(-1.0, min(1.0, cosine))))


def compute_posture(person: PersonPose) -> dict[str, Any]:
    """Calcule des indicateurs explicables, sans interprétation médicale."""
    k = person.keypoints
    angles: list[dict[str, Any]] = []
    for key, label, ia, ib, ic in ANGLE_TRIPLES:
        conf = float(min(k[ia, 2], k[ib, 2], k[ic, 2]))
        value = angle_deg(k[ia], k[ib], k[ic]) if conf > 0 else float("nan")
        angles.append(
            {
                "key": key,
                "label": label,
                "value_deg": None if math.isnan(value) else round(value, 1),
                "confidence": round(conf, 3),
                "quality": _confidence_level(conf),
            }
        )

    posture: dict[str, Any] = {"angles": angles}
    # Inclinaison du tronc : axe bassin -> cou par rapport à la verticale.
    if min(k[8, 2], k[1, 2]) > 0:
        dx = float(k[1, 0] - k[8, 0])
        dy = float(k[1, 1] - k[8, 1])
        value = math.degrees(math.atan2(abs(dx), max(abs(dy), 1e-6)))
        conf = float(min(k[8, 2], k[1, 2]))
        posture["trunk_tilt"] = {
            "value_deg": round(value, 1),
            "confidence": round(conf, 3),
            "quality": _confidence_level(conf),
            "status": _status_from_thresholds(value, 10.0, 20.0),
        }
    else:
        posture["trunk_tilt"] = None

    # Inclinaison de la ligne des épaules par rapport à l'horizontale.
    if min(k[2, 2], k[5, 2]) > 0:
        dx = float(k[5, 0] - k[2, 0])
        dy = float(k[5, 1] - k[2, 1])
        value = math.degrees(math.atan2(abs(dy), max(abs(dx), 1e-6)))
        conf = float(min(k[2, 2], k[5, 2]))
        posture["shoulder_tilt"] = {
            "value_deg": round(value, 1),
            "confidence": round(conf, 3),
            "quality": _confidence_level(conf),
            "status": _status_from_thresholds(value, 5.0, 12.0),
        }
    else:
        posture["shoulder_tilt"] = None

    # Décalage horizontal entre le milieu des épaules et celui des hanches.
    if min(k[2, 2], k[5, 2], k[9, 2], k[12, 2]) > 0:
        shoulder_width = float(np.linalg.norm(k[5, :2] - k[2, :2]))
        shoulder_mid_x = float((k[2, 0] + k[5, 0]) / 2)
        hip_mid_x = float((k[9, 0] + k[12, 0]) / 2)
        offset = abs(shoulder_mid_x - hip_mid_x) / max(shoulder_width, 1.0) * 100.0
        conf = float(min(k[2, 2], k[5, 2], k[9, 2], k[12, 2]))
        posture["shoulder_hip_offset"] = {
            "value_pct": round(offset, 1),
            "confidence": round(conf, 3),
            "quality": _confidence_level(conf),
            "status": _status_from_thresholds(offset, 15.0, 35.0),
        }
    else:
        posture["shoulder_hip_offset"] = None

    conf_mask = k[:, 2] >= 0.3
    posture["coverage"] = {
        "visible_points": int(conf_mask.sum()),
        "total_points": 25,
        "ratio_pct": round(float(conf_mask.mean() * 100.0), 1),
    }
    posture["disclaimer"] = (
        "Indicateurs géométriques d'aide à l'analyse ; ils ne constituent pas "
        "un diagnostic médical et ne remplacent pas une évaluation professionnelle."
    )
    return posture
