"""Lissage temporel des points clés et des prédictions de posture."""

from __future__ import annotations

from collections import Counter, deque
from typing import Any

import numpy as np


class OneEuroFilter:
    """Filtre One Euro pour un signal scalaire échantillonné à pas variable."""

    def __init__(self, min_cutoff: float = 1.0, beta: float = 0.5, d_cutoff: float = 1.0) -> None:
        self.min_cutoff = float(min_cutoff)
        self.beta = float(beta)
        self.d_cutoff = float(d_cutoff)
        self.x_prev: float | None = None
        self.dx_prev: float | None = None
        self.t_prev: float | None = None

    @staticmethod
    def _alpha(cutoff: float, dt: float) -> float:
        tau = 1.0 / (2.0 * np.pi * max(cutoff, 1e-6))
        return 1.0 / (1.0 + tau / max(dt, 1e-6))

    def reset(self) -> None:
        self.x_prev = None
        self.dx_prev = None
        self.t_prev = None

    def __call__(self, x: float, timestamp: float) -> float:
        x = float(x)
        timestamp = float(timestamp)
        if self.x_prev is None or self.t_prev is None:
            self.x_prev = x
            self.t_prev = timestamp
            self.dx_prev = 0.0
            return x
        dt = max(timestamp - self.t_prev, 1e-3)
        dx = (x - self.x_prev) / dt
        a_d = self._alpha(self.d_cutoff, dt)
        dx_hat = a_d * dx + (1.0 - a_d) * (self.dx_prev if self.dx_prev is not None else dx)
        cutoff = self.min_cutoff + self.beta * abs(dx_hat)
        a = self._alpha(cutoff, dt)
        x_hat = a * x + (1.0 - a) * self.x_prev
        self.x_prev = x_hat
        self.dx_prev = dx_hat
        self.t_prev = timestamp
        return float(x_hat)


class FeatureSmoother:
    """Applique un filtre One Euro indépendant à chaque dimension du vecteur."""

    def __init__(self, dimension: int, min_cutoff: float = 1.0, beta: float = 0.35, d_cutoff: float = 1.0) -> None:
        self.dimension = int(dimension)
        self.params = {"min_cutoff": float(min_cutoff), "beta": float(beta), "d_cutoff": float(d_cutoff)}
        self.filters = [OneEuroFilter(**self.params) for _ in range(self.dimension)]

    def reset(self) -> None:
        for f in self.filters:
            f.reset()

    def __call__(self, vector: np.ndarray, timestamp: float) -> np.ndarray:
        values = np.asarray(vector, dtype=float).reshape(-1)
        if len(values) != self.dimension:
            raise ValueError(f"Dimension attendue {self.dimension}; reçu {len(values)}")
        return np.asarray([f(v, timestamp) for f, v in zip(self.filters, values)], dtype=np.float32)


class MajorityVote:
    """Vote majoritaire glissant pour stabiliser la classe affichée."""

    def __init__(self, window: int = 7) -> None:
        self.window = max(1, int(window))
        self.history: deque[str] = deque(maxlen=self.window)

    def reset(self) -> None:
        self.history.clear()

    def update(self, label: str) -> str:
        self.history.append(label)
        counts = Counter(self.history)
        # En cas d'égalité, conserver la classe la plus récente.
        best = max(counts.values())
        for candidate in reversed(self.history):
            if counts[candidate] == best:
                return candidate
        return label

    @property
    def stability(self) -> float:
        if not self.history:
            return 0.0
        return max(Counter(self.history).values()) / len(self.history)
