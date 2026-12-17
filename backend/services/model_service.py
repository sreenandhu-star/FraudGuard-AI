from pathlib import Path
from typing import Any
import joblib
import numpy as np
import pandas as pd
import sklearn

from backend.config import Config

DEFAULT_FEATURES = ["Time"] + [f"V{i}" for i in range(1, 29)] + ["Amount"]


class ModelLoadError(Exception):
    pass


class ModelService:
    """Singleton wrapper around the trained PKL package."""

    def __init__(self):
        self.model: Any = None
        self.scaler: Any = None
        self.features: list[str] = list(DEFAULT_FEATURES)
        self.threshold: float = 0.50
        self.sklearn_version: str = sklearn.__version__
        self.loaded: bool = False
        self.meta: dict[str, Any] = {}

    def load(self) -> dict[str, Any]:
        path = Path(Config.MODEL_PATH)
        if not path.exists():
            raise ModelLoadError(f"Model file not found: {path}")

        try:
            pkg = joblib.load(path)
        except Exception as e:
            raise ModelLoadError(
                f"Failed to load PKL. Scikit-learn installed={self.sklearn_version}. "
                f"Error: {e}. Ensure sklearn version matches training."
            )

        if not isinstance(pkg, dict):
            raise ModelLoadError("PKL is not a dict with keys model/scaler/features.")

        for key in ("model", "scaler", "features"):
            if key not in pkg:
                raise ModelLoadError(f"Missing key in PKL: '{key}'")

        self.model = pkg["model"]
        self.scaler = pkg["scaler"]
        self.features = [str(f) for f in pkg["features"]]
        raw_thresh = pkg.get("threshold", 0.50)
        try:
            self.threshold = float(raw_thresh)
        except (TypeError, ValueError):
            self.threshold = 0.50

        if len(self.features) != 30:
            raise ModelLoadError(
                f"Expected 30 features, found {len(self.features)}."
            )
        if not hasattr(self.model, "predict") or not hasattr(self.model, "predict_proba"):
            raise ModelLoadError("Model lacks predict/predict_proba.")

        self.loaded = True
        self.meta = {
            "n_features": len(self.features),
            "features": self.features,
            "model_class": type(self.model).__name__,
            "scaler_class": type(self.scaler).__name__ if self.scaler is not None else "None",
            "threshold": self.threshold,
            "sklearn_version": self.sklearn_version,
        }
        return self.meta

    def ensure_loaded(self) -> None:
        if not self.loaded:
            self.load()

    def _validate_row(self, row: dict[str, Any]) -> np.ndarray:
        missing = [f for f in self.features if f not in row]
        if missing:
            raise ValueError(f"Missing features: {missing}")
        out = []
        for f in self.features:
            try:
                v = float(row[f])
            except (TypeError, ValueError):
                raise ValueError(f"Feature '{f}' is not numeric: {row[f]!r}")
            if not np.isfinite(v):
                raise ValueError(f"Feature '{f}' is not finite: {v}")
            out.append(v)
        return np.array(out, dtype=float)

    def _transform_inputs(self, X: np.ndarray) -> Any:
        if self.scaler is None:
            scaled = X
        else:
            x_for_scaler: Any = (
                pd.DataFrame(X, columns=self.features)
                if hasattr(self.scaler, "feature_names_in_")
                else X
            )
            scaled = self.scaler.transform(x_for_scaler)  # never refit

        if hasattr(self.model, "feature_names_in_") and not isinstance(scaled, pd.DataFrame):
            return pd.DataFrame(scaled, columns=self.features)
        return scaled

    def predict_one(self, row: dict[str, Any]) -> dict[str, Any]:
        self.ensure_loaded()
        x = self._validate_row(row).reshape(1, -1)
        x_in = self._transform_inputs(x)
        proba_row = self.model.predict_proba(x_in)[0]
        proba = float(proba_row[1]) if len(proba_row) > 1 else float(proba_row[0])
        if "threshold" in self.meta and self.threshold != 0.50:
            pred = 1 if proba >= self.threshold else 0
        else:
            pred = int(self.model.predict(x_in)[0])
        return {"prediction": pred, "fraud_probability": round(proba, 6)}

    def predict_many(self, rows: list[dict[str, Any]]) -> list[dict[str, Any]]:
        self.ensure_loaded()
        if not rows:
            return []
        X = np.vstack([self._validate_row(r) for r in rows])
        X_in = self._transform_inputs(X)
        preds = self.model.predict(X_in)
        probs = self.model.predict_proba(X_in)
        use_custom_thresh = self.threshold != 0.50
        out: list[dict[str, Any]] = []
        for p, pr in zip(preds, probs):
            proba = float(pr[1]) if len(pr) > 1 else float(pr[0])
            pred_val = (1 if proba >= self.threshold else 0) if use_custom_thresh else int(p)
            out.append({"prediction": pred_val, "fraud_probability": round(proba, 6)})
        return out


# module-level singleton
model_service = ModelService()
