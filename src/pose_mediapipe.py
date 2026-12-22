"""Extraction des 33 points clés 3D avec MediaPipe Pose (BlazePose), sur CPU."""

from __future__ import annotations

import os
import time
import unicodedata
from dataclasses import dataclass
from pathlib import Path
from typing import Any

os.environ.setdefault("GLOG_minloglevel", "2")

import cv2
import numpy as np

LANDMARK_NAMES: tuple[str, ...] = (
    "nez",
    "œil gauche interne", "œil gauche", "œil gauche externe",
    "œil droit interne", "œil droit", "œil droit externe",
    "oreille gauche", "oreille droite",
    "coin gauche de la bouche", "coin droit de la bouche",
    "épaule gauche", "épaule droite",
    "coude gauche", "coude droit",
    "poignet gauche", "poignet droit",
    "auriculaire gauche", "auriculaire droit",
    "index gauche", "index droit",
    "pouce gauche", "pouce droit",
    "hanche gauche", "hanche droite",
    "genou gauche", "genou droit",
    "cheville gauche", "cheville droite",
    "talon gauche", "talon droit",
    "pointe du pied gauche", "pointe du pied droit",
)

LANDMARK_NAMES_EN: tuple[str, ...] = (
    "nose",
    "left_eye_inner", "left_eye", "left_eye_outer",
    "right_eye_inner", "right_eye", "right_eye_outer",
    "left_ear", "right_ear",
    "mouth_left", "mouth_right",
    "left_shoulder", "right_shoulder",
    "left_elbow", "right_elbow",
    "left_wrist", "right_wrist",
    "left_pinky", "right_pinky",
    "left_index", "right_index",
    "left_thumb", "right_thumb",
    "left_hip", "right_hip",
    "left_knee", "right_knee",
    "left_ankle", "right_ankle",
    "left_heel", "right_heel",
    "left_foot_index", "right_foot_index",
)

POSE_CONNECTIONS: tuple[tuple[int, int], ...] = (
    (0, 1), (1, 2), (2, 3), (3, 7),
    (0, 4), (4, 5), (5, 6), (6, 8),
    (9, 10),
    (11, 12), (11, 13), (13, 15), (15, 17), (15, 19), (15, 21),
    (12, 14), (14, 16), (16, 18), (16, 20), (16, 22),
    (11, 23), (12, 24), (23, 24),
    (23, 25), (25, 27), (27, 29), (27, 31),
    (24, 26), (26, 28), (28, 30), (28, 32),
)


@dataclass
class Pose33Result:
    """Points MediaPipe Pose : x, y, z, visibilité, présence pour chaque point."""

    image_landmarks: np.ndarray | None   # (33, 5) coordonnées normalisées dans l'image
    world_landmarks: np.ndarray | None   # (33, 5) coordonnées 3D en mètres, origine aux hanches
    latency_ms: float
    normalized_size: tuple[int, int]

    @property
    def detected(self) -> bool:
        return self.image_landmarks is not None and self.world_landmarks is not None

    @property
    def mean_visibility(self) -> float:
        if self.image_landmarks is None:
            return 0.0
        return float(np.mean(self.image_landmarks[:, 3]))

    def to_dict(self) -> dict[str, Any]:
        return {
            "detected": self.detected,
            "latency_ms": round(float(self.latency_ms), 2),
            "normalized_size": list(self.normalized_size),
            "mean_visibility": round(self.mean_visibility, 4),
            "image_landmarks": self.image_landmarks.round(6).tolist() if self.image_landmarks is not None else None,
            "world_landmarks": self.world_landmarks.round(6).tolist() if self.world_landmarks is not None else None,
        }


def resize_for_pose(image_bgr: np.ndarray, max_width: int = 960, max_height: int = 720) -> np.ndarray:
    """Normalise la résolution d'une image ou d'une trame sans déformer le ratio."""
    h, w = image_bgr.shape[:2]
    scale = min(1.0, float(max_width) / max(w, 1), float(max_height) / max(h, 1))
    if scale >= 0.999:
        return image_bgr
    new_size = (max(1, int(round(w * scale))), max(1, int(round(h * scale))))
    return cv2.resize(image_bgr, new_size, interpolation=cv2.INTER_AREA)


def landmarks_to_array(landmarks: Any) -> np.ndarray:
    return np.asarray(
        [[p.x, p.y, p.z, getattr(p, "visibility", 0.0), getattr(p, "presence", 0.0)] for p in landmarks.landmark],
        dtype=np.float32,
    )


class Pose33Extractor:
    """Enveloppe MediaPipe Pose (BlazePose) pour images fixes ou vidéo.

    Le modèle par défaut est le modèle Pose complet de MediaPipe
    (`model_complexity=1`) exécuté sur CPU. Pour une image fixe, mettre
    `static_image_mode=True`; pour une vidéo ou la webcam, `False` active le
    suivi entre trames.
    """

    def __init__(
        self,
        static_image_mode: bool = True,
        model_complexity: int = 1,
        min_detection_confidence: float = 0.5,
        min_tracking_confidence: float = 0.5,
        smooth_landmarks: bool = True,
        max_width: int = 960,
        max_height: int = 720,
    ) -> None:
        import mediapipe as mp

        self._pose = mp.solutions.pose.Pose(
            static_image_mode=static_image_mode,
            model_complexity=int(model_complexity),
            smooth_landmarks=bool(smooth_landmarks),
            enable_segmentation=False,
            min_detection_confidence=float(min_detection_confidence),
            min_tracking_confidence=float(min_tracking_confidence),
        )
        self.static_image_mode = bool(static_image_mode)
        self.model_complexity = int(model_complexity)
        self.max_width = int(max_width)
        self.max_height = int(max_height)

    def process(self, image_bgr: np.ndarray) -> Pose33Result:
        if image_bgr is None or image_bgr.size == 0:
            raise ValueError("Image vide ou illisible.")
        if image_bgr.ndim == 2:
            image_bgr = cv2.cvtColor(image_bgr, cv2.COLOR_GRAY2BGR)
        normalized = resize_for_pose(image_bgr, self.max_width, self.max_height)
        rgb = cv2.cvtColor(normalized, cv2.COLOR_BGR2RGB)
        rgb.flags.writeable = False
        started = time.perf_counter()
        output = self._pose.process(rgb)
        latency_ms = (time.perf_counter() - started) * 1000.0
        h, w = normalized.shape[:2]
        if output.pose_landmarks is None or output.pose_world_landmarks is None:
            return Pose33Result(None, None, latency_ms, (w, h))
        return Pose33Result(
            image_landmarks=landmarks_to_array(output.pose_landmarks),
            world_landmarks=landmarks_to_array(output.pose_world_landmarks),
            latency_ms=latency_ms,
            normalized_size=(w, h),
        )

    def close(self) -> None:
        self._pose.close()

    def __enter__(self) -> "Pose33Extractor":
        return self

    def __exit__(self, exc_type, exc, tb) -> None:
        self.close()


def draw_pose33(
    image_bgr: np.ndarray,
    result: Pose33Result,
    label: str | None = None,
    confidence: float | None = None,
    visibility_threshold: float = 0.35,
) -> np.ndarray:
    """Dessine les 33 points et le squelette MediaPipe avec le label de posture."""
    canvas = image_bgr.copy()
    h, w = canvas.shape[:2]
    scale = max(0.7, min(2.4, min(h, w) / 720.0))
    if result.image_landmarks is None:
        return canvas
    pts = result.image_landmarks
    colors = {"left": (190, 208, 53), "right": (104, 107, 255)}  # BGR
    for a, b in POSE_CONNECTIONS:
        if pts[a, 3] < visibility_threshold or pts[b, 3] < visibility_threshold:
            continue
        pa = (int(pts[a, 0] * w), int(pts[a, 1] * h))
        pb = (int(pts[b, 0] * w), int(pts[b, 1] * h))
        side = "left" if (a in (11, 13, 15, 17, 19, 21, 23, 25, 27, 29, 31) and b in (11, 13, 15, 17, 19, 21, 23, 25, 27, 29, 31)) else "right"
        if a in (23, 24) or b in (23, 24):
            col = (102, 209, 255)
        else:
            col = colors[side]
        cv2.line(canvas, pa, pb, (19, 34, 56), max(2, int(round(5 * scale))), cv2.LINE_AA)
        cv2.line(canvas, pa, pb, col, max(2, int(round(3 * scale))), cv2.LINE_AA)
    for idx in range(33):
        if pts[idx, 3] < visibility_threshold:
            continue
        center = (int(pts[idx, 0] * w), int(pts[idx, 1] * h))
        cv2.circle(canvas, center, max(3, int(round(4 * scale))), (250, 247, 240), -1, cv2.LINE_AA)
        cv2.circle(canvas, center, max(2, int(round(2.5 * scale))), (20, 30, 45), -1, cv2.LINE_AA)

    band = np.zeros_like(canvas)
    def ascii_text(value: str) -> str:
        value = unicodedata.normalize("NFKD", value).encode("ascii", "ignore").decode("ascii")
        return value.replace("·", "|").replace("—", "-")

    text_value = ascii_text(label or "Pose detectee")
    if confidence is not None:
        text_value += f"  |  {confidence * 100:.0f} %"
    font = cv2.FONT_HERSHEY_DUPLEX
    font_scale = max(0.55, min(0.95, w / 1100.0))
    (tw, th), _ = cv2.getTextSize(text_value, font, font_scale, 1)
    x1, y1 = int(16 * scale), int(16 * scale)
    x2, y2 = x1 + tw + int(32 * scale), y1 + th + int(24 * scale)
    overlay = canvas.copy()
    cv2.rectangle(overlay, (x1, y1), (x2, y2), (19, 34, 56), -1, cv2.LINE_AA)
    canvas = cv2.addWeighted(canvas, 0.22, overlay, 0.78, 0.0)
    cv2.putText(canvas, text_value, (x1 + int(16 * scale), y1 + th + int(10 * scale)),
                font, font_scale, (250, 247, 240), 1, cv2.LINE_AA)
    return canvas
