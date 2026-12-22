"""Moteur d'inférence OpenPose BODY_25 avec décodage PAF/Greedy Matching."""

from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

import cv2
import numpy as np

from .body25 import MODEL_PAF_ORDER, PAF_PAIRS, PART_NAMES


@dataclass
class RawMaps:
    """Cartes produites par le réseau avant décodage."""

    heatmaps: np.ndarray  # (25, h, w), valeurs dans [0, 1]
    pafs: np.ndarray      # (26, 2, h, w), composantes x et y


@dataclass
class PersonPose:
    """Pose d'une personne : 25 points (x, y, confiance) en pixels."""

    keypoints: np.ndarray
    limbs: list[tuple[int, int, float]] = field(default_factory=list)
    score: float = 0.0
    bbox: tuple[float, float, float, float] | None = None
    selection_score: float = 0.0

    @property
    def joint_count(self) -> int:
        return int(np.sum(self.keypoints[:, 2] > 0.0))

    def to_dict(self) -> dict[str, Any]:
        return {
            "score": round(float(self.score), 5),
            "selection_score": round(float(self.selection_score), 5),
            "bbox": [round(float(v), 2) for v in self.bbox] if self.bbox else None,
            "keypoints": [
                {
                    "id": idx,
                    "name": PART_NAMES[idx],
                    "x": round(float(x), 2),
                    "y": round(float(y), 2),
                    "confidence": round(float(conf), 5),
                }
                for idx, (x, y, conf) in enumerate(self.keypoints)
            ],
            "limbs": [
                {"a": int(a), "b": int(b), "score": round(float(score), 5)}
                for a, b, score in self.limbs
            ],
        }


@dataclass
class PoseResult:
    """Résultat complet d'une inférence."""

    persons: list[PersonPose]
    elapsed_ms: float
    input_size: tuple[int, int]  # (largeur, hauteur) du blob réseau
    image_size: tuple[int, int]  # (largeur, hauteur) de l'image source
    raw: RawMaps | None = None

    def best_person(self) -> PersonPose | None:
        """Retourne la personne la plus complète et la plus confiante."""
        if not self.persons:
            return None
        return max(self.persons, key=lambda p: p.selection_score)

    def to_dict(self) -> dict[str, Any]:
        return {
            "elapsed_ms": round(float(self.elapsed_ms), 3),
            "input_size": list(self.input_size),
            "image_size": list(self.image_size),
            "person_count": len(self.persons),
            "persons": [person.to_dict() for person in self.persons],
        }


def _bilinear_sample(field: np.ndarray, xs: np.ndarray, ys: np.ndarray) -> np.ndarray:
    """Échantillonne un champ 2D en coordonnées flottantes (x, y)."""
    h, w = field.shape
    xs = np.clip(xs, 0, w - 1)
    ys = np.clip(ys, 0, h - 1)
    x0 = np.floor(xs).astype(np.int32)
    y0 = np.floor(ys).astype(np.int32)
    x1 = np.minimum(x0 + 1, w - 1)
    y1 = np.minimum(y0 + 1, h - 1)
    wx = xs - x0
    wy = ys - y0
    top = field[y0, x0] * (1 - wx) + field[y0, x1] * wx
    bottom = field[y1, x0] * (1 - wx) + field[y1, x1] * wx
    return top * (1 - wy) + bottom * wy


def find_peaks(
    heatmap: np.ndarray,
    threshold: float,
    max_candidates: int = 64,
    nms_radius: int = 2,
) -> np.ndarray:
    """Détecte les maxima locaux d'une carte de chaleur.

    Retourne un tableau (N, 3) contenant x, y (coordonnées de la carte) et le
    score. Un raffinement par centroïde pondéré dans une fenêtre 5 x 5 donne
    une localisation sous-pixellaire.
    """
    if max_candidates <= 0:
        return np.empty((0, 3), dtype=np.float32)
    kernel = np.ones((3, 3), dtype=np.uint8)
    dilated = cv2.dilate(heatmap, kernel)
    mask = (heatmap >= dilated - 1e-7) & (heatmap >= threshold)
    ys, xs = np.nonzero(mask)
    if len(xs) == 0:
        return np.empty((0, 3), dtype=np.float32)

    order = np.argsort(heatmap[ys, xs])[::-1]
    h, w = heatmap.shape
    chosen: list[tuple[int, int, float]] = []
    for idx in order:
        x, y = int(xs[idx]), int(ys[idx])
        if all((x - px) ** 2 + (y - py) ** 2 > nms_radius**2 for px, py, _ in chosen):
            chosen.append((x, y, float(heatmap[y, x])))
            if len(chosen) >= max_candidates:
                break

    refined: list[tuple[float, float, float]] = []
    for x, y, conf in chosen:
        x0, x1 = max(0, x - 2), min(w, x + 3)
        y0, y1 = max(0, y - 2), min(h, y + 3)
        patch = np.clip(heatmap[y0:y1, x0:x1], 0.0, None)
        weight = float(patch.sum())
        if weight > 1e-8:
            yy, xx = np.mgrid[y0:y1, x0:x1]
            cx = float((patch * xx).sum() / weight)
            cy = float((patch * yy).sum() / weight)
        else:
            cx, cy = float(x), float(y)
        refined.append((cx, cy, conf))
    return np.asarray(refined, dtype=np.float32)


class OpenPoseBODY25:
    """Implémentation reproductible de l'inférence OpenPose BODY_25 (CPU/GPU).

    Le réseau est le fichier Caffe officiel BODY_25. Le décodage implémente les
    deux étapes historiques d'OpenPose : intégration linéaire des PAF pour
    scorer les associations entre points, puis appariement biparti glouton
    (Greedy Matching) pour chaque membre.
    """

    def __init__(
        self,
        prototxt: str | Path = "models/pose_deploy.prototxt",
        weights: str | Path = "models/pose_iter_584000.caffemodel",
        net_height: int = 368,
        backend: str = "cpu",
        num_threads: int | None = None,
        max_candidates: int = 64,
    ) -> None:
        self.prototxt = Path(prototxt)
        self.weights = Path(weights)
        if not self.prototxt.exists():
            raise FileNotFoundError(f"Prototxt introuvable : {self.prototxt}")
        if not self.weights.exists():
            raise FileNotFoundError(f"Poids introuvables : {self.weights}")
        self.net_height = int(net_height)
        self.backend = backend.lower()
        self.max_candidates = int(max_candidates)
        self.net = cv2.dnn.readNetFromCaffe(str(self.prototxt), str(self.weights))
        if self.backend == "cuda":
            self.net.setPreferableBackend(cv2.dnn.DNN_BACKEND_CUDA)
            self.net.setPreferableTarget(cv2.dnn.DNN_TARGET_CUDA)
        else:
            self.net.setPreferableBackend(cv2.dnn.DNN_BACKEND_OPENCV)
            self.net.setPreferableTarget(cv2.dnn.DNN_TARGET_CPU)
        if num_threads:
            cv2.setNumThreads(int(num_threads))

    @staticmethod
    def _input_width(width: int, height: int, net_height: int) -> int:
        ratio = width / float(height)
        raw = int(round(net_height * ratio / 8.0) * 8)
        return max(64, raw)

    @staticmethod
    def _peak_between(
        paf: np.ndarray,
        a: tuple[float, float],
        b: tuple[float, float],
        samples: int = 10,
    ) -> float:
        """Score d'association : moyenne de <PAF, vecteur unitaire> le long du segment."""
        xa, ya = a
        xb, yb = b
        xs = np.linspace(xa, xb, samples, dtype=np.float32)
        ys = np.linspace(ya, yb, samples, dtype=np.float32)
        vx, vy = xb - xa, yb - ya
        norm = float(np.hypot(vx, vy))
        if norm < 1e-6:
            return -1.0
        ux, uy = vx / norm, vy / norm
        px = _bilinear_sample(paf[0], xs, ys)
        py = _bilinear_sample(paf[1], xs, ys)
        return float(np.mean(px * ux + py * uy))

    @staticmethod
    def _components(edges: list[dict[str, Any]]) -> list[list[dict[str, Any]]]:
        """Composantes connexes du graphe de membres appariés."""
        adjacency: dict[tuple[int, int], list[tuple[int, int]]] = {}
        for edge in edges:
            na = (int(edge["a"]), int(edge["ai"]))
            nb = (int(edge["b"]), int(edge["bi"]))
            adjacency.setdefault(na, []).append(nb)
            adjacency.setdefault(nb, []).append(na)
        visited: set[tuple[int, int]] = set()
        groups: list[set[tuple[int, int]]] = []
        for node in adjacency:
            if node in visited:
                continue
            stack = [node]
            group: set[tuple[int, int]] = set()
            visited.add(node)
            while stack:
                current = stack.pop()
                group.add(current)
                for nxt in adjacency[current]:
                    if nxt not in visited:
                        visited.add(nxt)
                        stack.append(nxt)
            groups.append(group)
        return [list(g) for g in groups]

    def infer(
        self,
        image_bgr: np.ndarray,
        net_height: int | None = None,
        heatmap_threshold: float = 0.1,
        paf_threshold: float = 0.05,
        max_people: int = 16,
        min_joints: int = 3,
        keep_maps: bool = False,
    ) -> PoseResult:
        """Exécute le réseau et retourne les poses décodées.

        Args:
            image_bgr: image BGR (uint8) de forme H x W x 3.
            net_height: hauteur du blob ; -1 ou None utilise la valeur du moteur.
            heatmap_threshold: seuil des maxima de chaleur.
            paf_threshold: score PAF minimal pour accepter un membre.
            max_people: nombre maximal de personnes retournées.
            min_joints: nombre minimal de points pour conserver une personne.
            keep_maps: conserve les cartes brutes pour la visualisation.
        """
        import time

        if image_bgr is None or image_bgr.size == 0:
            raise ValueError("Image vide ou illisible.")
        if image_bgr.ndim == 2:
            image_bgr = cv2.cvtColor(image_bgr, cv2.COLOR_GRAY2BGR)
        elif image_bgr.shape[2] == 4:
            image_bgr = cv2.cvtColor(image_bgr, cv2.COLOR_BGRA2BGR)
        h, w = image_bgr.shape[:2]
        nh = int(net_height) if net_height and int(net_height) > 0 else self.net_height
        nw = self._input_width(w, h, nh)
        blob = cv2.dnn.blobFromImage(
            image_bgr, 1.0 / 255.0, (nw, nh), (0, 0, 0), swapRB=False, crop=False
        )
        self.net.setInput(blob)
        start = time.perf_counter()
        output = self.net.forward()
        elapsed_ms = (time.perf_counter() - start) * 1000.0
        # Sortie BODY_25 : 26 cartes (25 points + 1 canal auxiliaire) suivies
        # de 52 canaux PAF (26 membres x 2 composantes).
        if output.ndim != 4 or output.shape[1] < 78:
            raise RuntimeError(f"Sortie réseau inattendue : {output.shape}")
        heatmaps = np.ascontiguousarray(output[0, :25]).astype(np.float32)
        paf_flat = output[0, 26:78].astype(np.float32)
        pafs = paf_flat.reshape(26, 2, *heatmaps.shape[1:])
        out_h, out_w = heatmaps.shape[1:]

        candidates: list[np.ndarray] = [
            find_peaks(heatmaps[part], heatmap_threshold, self.max_candidates)
            for part in range(25)
        ]
        edges: list[dict[str, Any]] = []
        for channel_idx, pair_idx in enumerate(MODEL_PAF_ORDER):
            a, b = PAF_PAIRS[pair_idx]
            ca, cb = candidates[a], candidates[b]
            if len(ca) == 0 or len(cb) == 0:
                continue
            scores = np.full((len(ca), len(cb)), -1.0, dtype=np.float32)
            for ia, pa in enumerate(ca):
                for ib, pb in enumerate(cb):
                    scores[ia, ib] = self._peak_between(
                        pafs[channel_idx], (float(pa[0]), float(pa[1])), (float(pb[0]), float(pb[1]))
                    )
            # Appariement biparti glouton : les meilleurs scores d'abord.
            flat_order = np.argsort(scores.ravel())[::-1]
            used_a: set[int] = set()
            used_b: set[int] = set()
            for flat_idx in flat_order:
                ia, ib = np.unravel_index(int(flat_idx), scores.shape)
                score = float(scores[ia, ib])
                if score < paf_threshold:
                    break
                if ia in used_a or ib in used_b:
                    continue
                used_a.add(int(ia))
                used_b.add(int(ib))
                edges.append(
                    {
                        "a": a,
                        "b": b,
                        "ai": int(ia),
                        "bi": int(ib),
                        "score": score,
                    }
                )

        persons: list[PersonPose] = []
        for component in self._components(edges):
            best_for_part: dict[int, int] = {}
            for part, cand_idx in component:
                if part not in best_for_part:
                    best_for_part[part] = cand_idx
                elif candidates[part][cand_idx][2] > candidates[part][best_for_part[part]][2]:
                    best_for_part[part] = cand_idx
            if len(best_for_part) < min_joints:
                continue
            node_set = set(component)
            valid_edges = [
                e for e in edges
                if ((e["a"], e["ai"]) in node_set and (e["b"], e["bi"]) in node_set
                    and best_for_part.get(e["a"]) == e["ai"]
                    and best_for_part.get(e["b"]) == e["bi"])
            ]
            if not valid_edges:
                continue
            keypoints = np.zeros((25, 3), dtype=np.float32)
            for part, cand_idx in best_for_part.items():
                cx, cy, conf = candidates[part][cand_idx]
                keypoints[part] = (
                    cx * w / float(out_w),
                    cy * h / float(out_h),
                    conf,
                )
            confs = keypoints[:, 2][keypoints[:, 2] > 0]
            mean_conf = float(confs.mean()) if len(confs) else 0.0
            sel_score = mean_conf * float(np.sqrt(len(best_for_part)))
            xs = keypoints[:, 0][keypoints[:, 2] > 0]
            ys = keypoints[:, 1][keypoints[:, 2] > 0]
            pad = 0.04 * max(w, h)
            bbox = (
                float(max(0.0, xs.min() - pad)),
                float(max(0.0, ys.min() - pad)),
                float(min(float(w), xs.max() + pad)),
                float(min(float(h), ys.max() + pad)),
            )
            persons.append(
                PersonPose(
                    keypoints=keypoints,
                    limbs=[(int(e["a"]), int(e["b"]), float(e["score"])) for e in valid_edges],
                    score=mean_conf,
                    bbox=bbox,
                    selection_score=sel_score,
                )
            )
        persons.sort(key=lambda p: p.selection_score, reverse=True)
        persons = persons[: max(1, int(max_people))]
        raw = RawMaps(heatmaps=heatmaps, pafs=pafs) if keep_maps else None
        return PoseResult(
            persons=persons,
            elapsed_ms=elapsed_ms,
            input_size=(nw, nh),
            image_size=(w, h),
            raw=raw,
        )
