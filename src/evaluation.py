"""Métriques d'évaluation : PCK, OKS, intervalles de confiance."""

from __future__ import annotations

from typing import Any, Iterable

import numpy as np

from .body25 import BODY25_TO_COCO17, COCO17_NAMES, COCO17_SIGMAS
from .engine import PersonPose


def prediction_to_coco17(person: PersonPose) -> np.ndarray:
    """Convertit les 25 points BODY_25 en 17 points COCO (x, y, confiance)."""
    pred = np.zeros((17, 3), dtype=np.float32)
    for b25_idx, coco_idx in BODY25_TO_COCO17.items():
        pred[coco_idx] = person.keypoints[b25_idx]
    return pred


def oks(
    pred: np.ndarray,
    gt: np.ndarray,
    bbox_xywh: Iterable[float],
    confidence_threshold: float = 0.1,
) -> float:
    """Object Keypoint Similarity (COCO).

    OKS = moyenne_i exp(-d_i² / (2 s² k_i²)), avec k_i = 2 sigma_i et
    s² = surface de la boîte englobante. Les points non annotés (v = 0) sont
    ignorés. Un point prédit sous le seuil de confiance compte comme manquant.
    """
    bbox = np.asarray(list(bbox_xywh), dtype=float)
    area = max(float(bbox[2] * bbox[3]), 1.0)
    valid = gt[:, 2] > 0
    if not valid.any():
        return 0.0
    sigmas = np.asarray(COCO17_SIGMAS, dtype=float)
    d2 = np.sum((pred[:, :2].astype(float) - gt[:, :2].astype(float)) ** 2, axis=1)
    k = np.exp(-d2 / (2.0 * area * (2.0 * sigmas) ** 2))
    present = (pred[:, 2] >= confidence_threshold) & valid
    return float(k[present].sum() / valid.sum())


def pck_joints(
    pred: np.ndarray,
    gt: np.ndarray,
    bbox_xywh: Iterable[float],
    threshold: float = 0.1,
    confidence_threshold: float = 0.1,
) -> np.ndarray:
    """Indicateur de réussite par point (PCK) ; les points manquants échouent."""
    bbox = np.asarray(list(bbox_xywh), dtype=float)
    diagonal = float(np.hypot(bbox[2], bbox[3]))
    valid = gt[:, 2] > 0
    present = (pred[:, 2] >= confidence_threshold) & valid
    distances = np.linalg.norm(pred[:, :2] - gt[:, :2], axis=1) / max(diagonal, 1e-6)
    return present & (distances <= threshold)


def normalized_errors(
    pred: np.ndarray,
    gt: np.ndarray,
    bbox_xywh: Iterable[float],
    confidence_threshold: float = 0.1,
) -> np.ndarray:
    """Erreur euclidienne normalisée par la diagonale de la boîte GT."""
    bbox = np.asarray(list(bbox_xywh), dtype=float)
    diagonal = float(np.hypot(bbox[2], bbox[3]))
    errors = np.linalg.norm(pred[:, :2] - gt[:, :2], axis=1) / max(diagonal, 1e-6)
    errors[(pred[:, 2] < confidence_threshold) | (gt[:, 2] <= 0)] = np.nan
    return errors


def evaluate_prediction(
    person: PersonPose | None,
    gt_keypoints: np.ndarray,
    bbox_xywh: Iterable[float],
) -> dict[str, Any]:
    """Évalue une personne prédite contre les points COCO-17 de référence."""
    gt = np.asarray(gt_keypoints, dtype=float)
    valid = gt[:, 2] > 0
    if person is None:
        pred = np.zeros((17, 3), dtype=np.float32)
    else:
        pred = prediction_to_coco17(person)
    oks_value = oks(pred, gt, bbox_xywh)
    bits: dict[str, Any] = {}
    for threshold in (0.05, 0.10, 0.20):
        hits = pck_joints(pred, gt, bbox_xywh, threshold)
        bits[f"pck_{int(threshold * 100):02d}"] = float(hits.sum() / max(valid.sum(), 1))
        if abs(threshold - 0.10) < 1e-9:
            bits["pck_at_10_hits"] = hits.astype(int).tolist()
    errors = normalized_errors(pred, gt, bbox_xywh)
    bits.update(
        {
            "oks": round(oks_value, 6),
            "joints_gt": int(valid.sum()),
            "joints_predicted": int(((pred[:, 2] >= 0.1) & valid).sum()),
            "mean_normalized_error": None if np.isnan(errors).all() else round(float(np.nanmean(errors)), 6),
            "normalized_errors": [None if np.isnan(v) else round(float(v), 6) for v in errors],
        }
    )
    return bits


def bootstrap_ci(
    values: Iterable[float],
    n_bootstrap: int = 5000,
    seed: int = 42,
    alpha: float = 0.05,
) -> tuple[float, float]:
    """Intervalle de confiance percentile par bootstrap au niveau image."""
    array = np.asarray(list(values), dtype=float)
    if len(array) == 0:
        return float("nan"), float("nan")
    rng = np.random.default_rng(seed)
    indices = rng.integers(0, len(array), size=(n_bootstrap, len(array)))
    means = array[indices].mean(axis=1)
    return float(np.quantile(means, alpha / 2)), float(np.quantile(means, 1 - alpha / 2))


def aggregate_metrics(images: list[dict[str, Any]]) -> dict[str, Any]:
    """Agrège les métriques par image et produit les statistiques par point."""
    if not images:
        raise ValueError("Aucune image à agréger.")
    summary: dict[str, Any] = {
        "n_images": len(images),
        "oks_moyen": round(float(np.mean([im["oks"] for im in images])), 4),
        "pck_05": round(float(np.mean([im["pck_05"] for im in images])), 4),
        "pck_10": round(float(np.mean([im["pck_10"] for im in images])), 4),
        "pck_20": round(float(np.mean([im["pck_20"] for im in images])), 4),
        "taux_ok": round(float(np.mean([im["oks"] >= 0.5 for im in images])), 4),
        "joints_gt": int(sum(im["joints_gt"] for im in images)),
        "joints_predits": int(sum(im["joints_predicted"] for im in images)),
        "taux_presence": round(
            float(sum(im["joints_predicted"] for im in images) / max(sum(im["joints_gt"] for im in images), 1)), 4
        ),
    }
    for key, source in (
        ("oks", "oks"),
        ("pck_10", "pck_10"),
        ("pck_20", "pck_20"),
    ):
        low, high = bootstrap_ci([im[source] for im in images], seed=2026)
        summary[f"ic95_{key}"] = [round(low, 4), round(high, 4)]

    per_keypoint: list[dict[str, Any]] = []
    for idx, name in enumerate(COCO17_NAMES):
        present_count = 0
        hit_count = 0
        oks_terms: list[float] = []
        errors: list[float] = []
        gt_count = 0
        for im in images:
            gt_count += int(im.get("gt_valid", [False] * 17)[idx])
            if idx < len(im["normalized_errors"]):
                error = im["normalized_errors"][idx]
                hits = im["pck_at_10_hits"][idx]
                if error is not None:
                    errors.append(error)
                    hit_count += int(hits)
                    # Le point est prédit avec assez de confiance si l'erreur existe.
                    present_count += 1
        per_keypoint.append(
            {
                "index": idx,
                "point": name,
                "n_annotes": gt_count,
                "n_predits": present_count,
                "taux_presence": round(present_count / max(gt_count, 1), 4),
                "taux_reussite_10": round(hit_count / max(gt_count, 1), 4),
                "erreur_normalisee_moyenne": round(float(np.mean(errors)), 4) if errors else None,
            }
        )
    summary["par_point"] = per_keypoint
    return summary
