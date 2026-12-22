"""Entraîne et compare KNN et SVM sur les features géométriques MediaPipe.

Usage (Python 3.12 + scikit-learn) :
    python scripts/train_posture_classifier.py
"""

from __future__ import annotations

import json
import sys
from pathlib import Path
from typing import Any

import joblib
import numpy as np
import pandas as pd
from sklearn.base import clone
from sklearn.decomposition import PCA
from sklearn.dummy import DummyClassifier
from sklearn.metrics import (
    accuracy_score,
    balanced_accuracy_score,
    classification_report,
    confusion_matrix,
    f1_score,
)
from sklearn.model_selection import GridSearchCV, StratifiedGroupKFold
from sklearn.neighbors import KNeighborsClassifier
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import StandardScaler
from sklearn.svm import SVC

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from src.posture_features import FEATURE_VERSION, normalized_feature_names  # noqa: E402

FEATURES_PATH = ROOT / "data" / "mpii" / "processed" / "features.csv"
OUT = ROOT / "outputs" / "posture"
MODELS = ROOT / "models"
CLASSES = ["debout", "assis", "bras_leves"]
CLASS_LABELS = {"debout": "Debout", "assis": "Assis", "bras_leves": "Bras levés"}
META_COLUMNS = ["image", "label", "split", "video_id", "activity", "mean_visibility"]


def bootstrap_ci(values: np.ndarray, n: int = 5000, seed: int = 42) -> list[float]:
    rng = np.random.default_rng(seed)
    indices = rng.integers(0, len(values), size=(n, len(values)))
    means = values[indices].mean(axis=1)
    return [round(float(np.quantile(means, 0.025)), 4), round(float(np.quantile(means, 0.975)), 4)]


def metrics_for(y_true: list[str], y_pred: list[str]) -> dict[str, Any]:
    truth = np.asarray(y_true)
    pred = np.asarray(y_pred)
    labels = CLASSES
    matrix = confusion_matrix(truth, pred, labels=labels)
    report = classification_report(truth, pred, labels=labels, digits=4, zero_division=0, output_dict=True)
    accuracy = accuracy_score(truth, pred)
    hits = (truth == pred).astype(float)
    return {
        "accuracy": round(float(accuracy), 4),
        "accuracy_ic95": bootstrap_ci(hits, seed=2026),
        "balanced_accuracy": round(float(balanced_accuracy_score(truth, pred)), 4),
        "macro_f1": round(float(f1_score(truth, pred, labels=labels, average="macro", zero_division=0)), 4),
        "n_test": int(len(truth)),
        "confusion_matrix": matrix.tolist(),
        "labels": labels,
        "par_classe": {
            label: {
                "precision": round(float(report[label]["precision"]), 4),
                "rappel": round(float(report[label]["recall"]), 4),
                "f1": round(float(report[label]["f1-score"]), 4),
                "support": int(report[label]["support"]),
            }
            for label in labels
        },
    }


def make_pca() -> PCA:
    return PCA(n_components=0.95, svd_solver="full", random_state=42)


def main() -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    MODELS.mkdir(parents=True, exist_ok=True)
    frame = pd.read_csv(FEATURES_PATH, encoding="utf-8")
    feature_names = normalized_feature_names()
    missing = [c for c in META_COLUMNS + feature_names if c not in frame.columns]
    if missing:
        raise KeyError(f"Colonnes manquantes : {missing[:10]}")
    frame = frame[frame["label"].isin(CLASSES)].copy()
    train = frame[frame["split"] == "train"].reset_index(drop=True)
    test = frame[frame["split"] == "val"].reset_index(drop=True)
    print(f"Train : {len(train)} images, {train['video_id'].nunique()} vidéos | Test : {len(test)} images, {test['video_id'].nunique()} vidéos")
    print("Train par classe :", train["label"].value_counts().to_dict(), "| Test :", test["label"].value_counts().to_dict())
    # Vérification de la séparation par vidéo.
    overlap = set(train["video_id"]) & set(test["video_id"])
    if overlap:
        raise AssertionError(f"Vidéos présentes dans train et test : {sorted(overlap)[:5]}")
    X_train = train[feature_names].to_numpy(dtype=float)
    y_train = train["label"].to_numpy()
    groups_train = train["video_id"].to_numpy()
    X_test = test[feature_names].to_numpy(dtype=float)
    y_test = test["label"].to_numpy()

    cv = StratifiedGroupKFold(n_splits=5, shuffle=True, random_state=42)
    models: dict[str, dict[str, Any]] = {}

    # --- KNN ---
    knn_pipe = Pipeline([
        ("scaler", StandardScaler()),
        ("pca", make_pca()),
        ("model", KNeighborsClassifier()),
    ])
    knn_grid = {
        "model__n_neighbors": [3, 5, 7, 9, 11, 15, 21],
        "model__weights": ["uniform", "distance"],
        "model__metric": ["euclidean", "manhattan"],
    }
    knn_search = GridSearchCV(knn_pipe, knn_grid, cv=cv, scoring="f1_macro", n_jobs=-1, refit=True, return_train_score=False)
    knn_search.fit(X_train, y_train, groups=groups_train)
    models["knn"] = {
        "name": "KNN",
        "estimator": knn_search.best_estimator_,
        "best_params": {k.replace("model__", ""): v for k, v in knn_search.best_params_.items()},
        "cv_macro_f1": round(float(knn_search.best_score_), 4),
        "n_components_pca": int(knn_search.best_estimator_.named_steps["pca"].n_components_),
        "fit_seconds": None,
    }
    print("KNN :", models["knn"]["best_params"], "CV macro-F1 =", models["knn"]["cv_macro_f1"])

    # --- SVM RBF ---
    svm_pipe = Pipeline([
        ("scaler", StandardScaler()),
        ("pca", make_pca()),
        ("model", SVC(kernel="rbf", probability=True, random_state=42)),
    ])
    svm_grid = {
        "model__C": [0.1, 1.0, 10.0, 100.0],
        "model__gamma": ["scale", 0.001, 0.01, 0.1],
    }
    svm_search = GridSearchCV(svm_pipe, svm_grid, cv=cv, scoring="f1_macro", n_jobs=-1, refit=True, return_train_score=False)
    svm_search.fit(X_train, y_train, groups=groups_train)
    models["svm"] = {
        "name": "SVM",
        "estimator": svm_search.best_estimator_,
        "best_params": {k.replace("model__", ""): v for k, v in svm_search.best_params_.items()},
        "cv_macro_f1": round(float(svm_search.best_score_), 4),
        "n_components_pca": int(svm_search.best_estimator_.named_steps["pca"].n_components_),
        "fit_seconds": None,
    }
    print("SVM :", models["svm"]["best_params"], "CV macro-F1 =", models["svm"]["cv_macro_f1"])

    # --- Baseline naïve ---
    dummy = DummyClassifier(strategy="most_frequent")
    dummy.fit(X_train, y_train)

    # --- Évaluation sur le test vidéo-dédié ---
    metrics_all: dict[str, Any] = {}
    comparison_rows: list[dict[str, Any]] = []
    prediction_rows: dict[str, np.ndarray] = {}
    proba_all: dict[str, np.ndarray] = {}
    for key, info in models.items():
        estimator = info["estimator"]
        predicted = estimator.predict(X_test)
        proba = estimator.predict_proba(X_test)
        metrics_all[key] = {**metrics_for(y_test.tolist(), predicted.tolist()), **{
            "name": info["name"], "best_params": info["best_params"],
            "cv_macro_f1": info["cv_macro_f1"], "n_components_pca": info["n_components_pca"],
        }}
        prediction_rows[key] = predicted
        proba_all[key] = proba
        comparison_rows.append({
            "modele": info["name"], "cv_macro_f1": info["cv_macro_f1"],
            "test_accuracy": metrics_all[key]["accuracy"], "test_balanced_accuracy": metrics_all[key]["balanced_accuracy"],
            "test_macro_f1": metrics_all[key]["macro_f1"], "n_test": metrics_all[key]["n_test"],
            "n_components_pca": info["n_components_pca"], "parametres": json.dumps(info["best_params"], ensure_ascii=False),
        })
        joblib.dump(estimator, MODELS / f"posture_{key}.joblib")
        print(f"{info['name']} test : accuracy={metrics_all[key]['accuracy']:.3f} "
              f"balanced={metrics_all[key]['balanced_accuracy']:.3f} macro-F1={metrics_all[key]['macro_f1']:.3f}")

    dummy_pred = dummy.predict(X_test)
    dummy_metrics = metrics_for(y_test.tolist(), dummy_pred.tolist())
    comparison_rows.append({
        "modele": "Baseline majoritaire", "cv_macro_f1": None, "test_accuracy": dummy_metrics["accuracy"],
        "test_balanced_accuracy": dummy_metrics["balanced_accuracy"], "test_macro_f1": dummy_metrics["macro_f1"],
        "n_test": dummy_metrics["n_test"], "n_components_pca": None, "parametres": "classe majoritaire",
    })
    metrics_all["baseline"] = dummy_metrics
    joblib.dump(dummy, MODELS / "posture_baseline.joblib")

    best_key = max(("knn", "svm"), key=lambda k: (metrics_all[k]["macro_f1"], metrics_all[k]["accuracy"]))
    test_export = test[["image", "label", "video_id", "activity"]].copy()
    for key in ("knn", "svm"):
        test_export[f"pred_{key}"] = prediction_rows[key]
        columns = list(models[key]["estimator"].classes_)
        for cls in CLASSES:
            idx = columns.index(cls) if cls in columns else None
            test_export[f"proba_{key}_{cls}"] = proba_all[key][:, idx] if idx is not None else 0.0
    test_export.to_csv(OUT / "test_predictions.csv", index=False, encoding="utf-8")
    pd.DataFrame(comparison_rows).to_csv(OUT / "model_comparison.csv", index=False, encoding="utf-8-sig")

    result = {
        "subject": "Sujet 9 — reconnaissance de posture avec MediaPipe Pose, KNN et SVM",
        "feature_version": FEATURE_VERSION,
        "n_features": len(feature_names),
        "classes": CLASSES,
        "class_labels": CLASS_LABELS,
        "train": {"n": int(len(train)), "videos": int(train["video_id"].nunique()), "par_classe": train["label"].value_counts().to_dict()},
        "test": {"n": int(len(test)), "videos": int(test["video_id"].nunique()), "par_classe": test["label"].value_counts().to_dict()},
        "cross_validation": "StratifiedGroupKFold(5) — groupes = vidéos sources, métrique = F1 macro",
        "held_out": "90 images MPII, 48 vidéos distinctes du train",
        "best_model": best_key,
        "metrics": metrics_all,
    }
    (OUT / "metrics.json").write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding="utf-8")
    meta = {
        "default_model": best_key,
        "feature_version": FEATURE_VERSION,
        "feature_dimension": 99,
        "features": feature_names,
        "classes": CLASSES,
        "class_labels": CLASS_LABELS,
        "models": {
            key: {
                "name": info["name"],
                "path": f"models/posture_{key}.joblib",
                "cv_macro_f1": info["cv_macro_f1"],
                "test_accuracy": metrics_all[key]["accuracy"],
                "test_macro_f1": metrics_all[key]["macro_f1"],
                "best_params": info["best_params"],
            }
            for key, info in models.items()
        },
    }
    (MODELS / "posture_classifier.json").write_text(json.dumps(meta, ensure_ascii=False, indent=2), encoding="utf-8")
    print("Meilleur modèle (F1 macro test) :", best_key)


if __name__ == "__main__":
    main()
