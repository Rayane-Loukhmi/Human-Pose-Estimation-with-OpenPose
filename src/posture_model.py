"""Chargement et inférence des classifieurs de posture KNN et SVM."""

from __future__ import annotations

import json
from dataclasses import dataclass
from pathlib import Path
from typing import Any

import joblib
import numpy as np


@dataclass
class PosturePrediction:
    label: str
    label_fr: str
    confidence: float
    model_key: str
    probabilities: dict[str, float]

    def to_dict(self) -> dict[str, Any]:
        return {
            "label": self.label,
            "label_fr": self.label_fr,
            "confidence": round(float(self.confidence), 4),
            "model_key": self.model_key,
            "probabilities": {k: round(float(v), 4) for k, v in self.probabilities.items()},
        }


class PostureClassifier:
    """Charge un pipeline joblib et prédit une classe à partir des 99 features."""

    def __init__(self, model_key: str = "svm", models_dir: str | Path = "models") -> None:
        self.models_dir = Path(models_dir)
        self.meta = json.loads((self.models_dir / "posture_classifier.json").read_text(encoding="utf-8"))
        key = model_key.lower()
        if key not in self.meta["models"]:
            raise ValueError(f"Modèle inconnu « {model_key} » ; choix : {list(self.meta['models'])}")
        self.model_key = key
        self.model_path = self.models_dir / f"posture_{key}.joblib"
        self.estimator = joblib.load(self.model_path)
        self.classes: list[str] = list(self.estimator.classes_)
        self.class_labels: dict[str, str] = self.meta["class_labels"]
        self.feature_dimension: int = int(self.meta["feature_dimension"])

    def predict(self, features: np.ndarray) -> PosturePrediction:
        vector = np.asarray(features, dtype=float).reshape(1, -1)
        if vector.shape[1] != self.feature_dimension:
            raise ValueError(f"Features attendues : {self.feature_dimension} dimensions ; reçu {vector.shape[1]}.")
        if not np.isfinite(vector).all():
            raise ValueError("Features non finies : impossible de classifier cette pose.")
        proba = self.estimator.predict_proba(vector)[0]
        index = int(np.argmax(proba))
        label = str(self.classes[index])
        return PosturePrediction(
            label=label,
            label_fr=self.class_labels.get(label, label),
            confidence=float(proba[index]),
            model_key=self.model_key,
            probabilities={str(cls): float(p) for cls, p in zip(self.classes, proba)},
        )
