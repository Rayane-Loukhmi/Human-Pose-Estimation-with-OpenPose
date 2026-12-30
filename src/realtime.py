"""Reconnaissance de posture en temps réel (webcam ou vidéo) avec MediaPipe."""

from __future__ import annotations

import argparse
import json
import sys
import time
from collections import Counter
from pathlib import Path
from typing import Any

import cv2
import numpy as np

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from src.pose_mediapipe import Pose33Extractor, draw_pose33, resize_for_pose  # noqa: E402
from src.posture_features import normalize_world_landmarks  # noqa: E402
from src.posture_model import PostureClassifier  # noqa: E402
from src.temporal_filter import FeatureSmoother, MajorityVote  # noqa: E402


class PostureSession:
    """Session vidéo : MediaPipe → features → lissage → KNN/SVM → vote glissant."""

    def __init__(
        self,
        model_key: str = "svm",
        smooth: bool = True,
        vote_window: int = 7,
        min_cutoff: float = 1.0,
        beta: float = 0.35,
        min_detection_confidence: float = 0.5,
        max_width: int = 960,
        max_height: int = 720,
    ) -> None:
        self.extractor = Pose33Extractor(
            static_image_mode=False,
            model_complexity=1,
            min_detection_confidence=min_detection_confidence,
            min_tracking_confidence=0.5,
            smooth_landmarks=True,
            max_width=max_width,
            max_height=max_height,
        )
        self.classifier = PostureClassifier(model_key=model_key, models_dir=ROOT / "models")
        self.smooth = smooth
        self.smoother = FeatureSmoother(99, min_cutoff=min_cutoff, beta=beta) if smooth else None
        self.vote = MajorityVote(vote_window)

    def reset(self) -> None:
        if self.smoother is not None:
            self.smoother.reset()
        self.vote.reset()

    def process(self, frame_bgr: np.ndarray, timestamp_s: float) -> dict[str, Any]:
        pose = self.extractor.process(frame_bgr)
        record: dict[str, Any] = {
            "detected": pose.detected,
            "pose_latency_ms": round(pose.latency_ms, 2),
            "raw_label": None,
            "label": None,
            "label_fr": None,
            "confidence": None,
            "probabilities": {},
            "mean_visibility": round(pose.mean_visibility, 4),
        }
        if not pose.detected:
            return {**record, "frame": frame_bgr}
        feature = normalize_world_landmarks(pose.world_landmarks)
        if self.smoother is not None:
            feature = self.smoother(feature, timestamp_s)
        prediction = self.classifier.predict(feature)
        stable_label = self.vote.update(prediction.label)
        stable_fr = self.classifier.class_labels.get(stable_label, stable_label)
        record.update(
            {
                "raw_label": prediction.label,
                "label": stable_label,
                "label_fr": stable_fr,
                "confidence": prediction.confidence,
                "probabilities": prediction.probabilities,
                "frame": draw_pose33(frame_bgr, pose, label=stable_fr, confidence=prediction.confidence),
            }
        )
        return record

    def close(self) -> None:
        self.extractor.close()


def run_source(
    source: str | int = 0,
    model_key: str = "svm",
    display: bool = True,
    output_video: str | None = None,
    max_frames: int | None = None,
    smooth: bool = True,
    camera_fps: float = 30.0,
    camera_width: int = 960,
    camera_height: int = 720,
) -> dict[str, Any]:
    """Traite une webcam (source=0) ou un fichier vidéo, avec affichage optionnel."""
    if isinstance(source, str) and source.isdigit():
        source = int(source)
    capture = cv2.VideoCapture(source)
    if not capture.isOpened():
        raise RuntimeError(
            f"Impossible d'ouvrir la source vidéo « {source} ». "
            "Vérifiez qu'une webcam est branchée et autorisée, ou utilisez --source chemin/vers/video.mp4."
        )
    if isinstance(source, int):
        capture.set(cv2.CAP_PROP_FRAME_WIDTH, camera_width)
        capture.set(cv2.CAP_PROP_FRAME_HEIGHT, camera_height)
        capture.set(cv2.CAP_PROP_FPS, camera_fps)
    fps = float(capture.get(cv2.CAP_PROP_FPS) or camera_fps)
    fps = fps if 1.0 <= fps <= 120.0 else camera_fps
    width = int(capture.get(cv2.CAP_PROP_FRAME_WIDTH) or camera_width)
    height = int(capture.get(cv2.CAP_PROP_FRAME_HEIGHT) or camera_height)
    writer = None
    if output_video:
        Path(output_video).parent.mkdir(parents=True, exist_ok=True)
        writer = cv2.VideoWriter(output_video, cv2.VideoWriter_fourcc(*"mp4v"), fps, (width, height))

    session = PostureSession(model_key=model_key, smooth=smooth)
    counts: Counter[str] = Counter()
    frame_index = 0
    display_times: list[float] = []
    started = time.perf_counter()
    try:
        while True:
            ok, frame = capture.read()
            if not ok:
                break
            frame = resize_for_pose(frame, 960, 720)
            timestamp_s = frame_index / fps
            record = session.process(frame, timestamp_s)
            annotated = record.pop("frame")
            if record["label"]:
                counts[record["label"]] += 1
            # FPS lissé pour l'affichage
            if record["pose_latency_ms"] > 0:
                inst_fps = 1000.0 / max(record["pose_latency_ms"], 1.0)
                display_times.append(inst_fps)
            fps_text = sum(display_times[-15:]) / max(len(display_times[-15:]), 1)
            overlay = f"MediaPipe 33 pts | {fps_text:.1f} fps"
            (overlay_w, _), _ = cv2.getTextSize(overlay, cv2.FONT_HERSHEY_SIMPLEX, 0.45, 1)
            cv2.putText(annotated, overlay, (max(12, annotated.shape[1] - overlay_w - 14), 24),
                        cv2.FONT_HERSHEY_SIMPLEX, 0.45, (250, 247, 240), 1, cv2.LINE_AA)
            if writer is not None:
                if annotated.shape[1] != width or annotated.shape[0] != height:
                    annotated = cv2.resize(annotated, (width, height))
                writer.write(annotated)
            if display:
                cv2.imshow("PoseVision — reconnaissance de posture (q pour quitter)", annotated)
                if cv2.waitKey(1) & 0xFF in (ord("q"), 27):
                    break
            frame_index += 1
            if max_frames is not None and frame_index >= max_frames:
                break
        elapsed = time.perf_counter() - started
        summary = {
            "source": str(source),
            "frames_processed": frame_index,
            "duration_s": round(elapsed, 2),
            "fps_moyen": round(frame_index / max(elapsed, 1e-6), 2),
            "counts": dict(counts),
            "model_key": model_key,
            "smooth": smooth,
            "output_video": output_video,
        }
    finally:
        session.close()
        capture.release()
        if writer is not None:
            writer.release()
        if display:
            cv2.destroyAllWindows()
    return summary


def main() -> None:
    parser = argparse.ArgumentParser(description="Reconnaissance de posture en temps réel (MediaPipe Pose + KNN/SVM).")
    parser.add_argument("--source", default="0", help="Index de webcam (0 par défaut) ou chemin d'une vidéo.")
    parser.add_argument("--model", default=None, choices=["knn", "svm"], help="Classifieur à utiliser.")
    parser.add_argument("--no-display", action="store_true", help="Désactive la fenêtre OpenCV.")
    parser.add_argument("--no-smooth", action="store_true", help="Désactive le filtre One Euro.")
    parser.add_argument("--output", default=None, help="Vidéo annotée de sortie (.mp4).")
    parser.add_argument("--max-frames", type=int, default=None)
    args = parser.parse_args()
    meta = json.loads((ROOT / "models" / "posture_classifier.json").read_text(encoding="utf-8"))
    model_key = args.model or meta.get("default_model", "svm")
    try:
        summary = run_source(
            source=args.source, model_key=model_key, display=not args.no_display,
            output_video=args.output, max_frames=args.max_frames, smooth=not args.no_smooth,
        )
    except RuntimeError as exc:
        print(f"[ERREUR] {exc}", file=sys.stderr)
        sys.exit(1)
    print(json.dumps(summary, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
