# inference
from __future__ import annotations

import json
from pathlib import Path
from typing import Any

import joblib
import pandas as pd


class InferenceEngine:
    """
    Load artifacts (pipeline + config + features) and run inference.
    No training here. Ever.
    """

    def __init__(self, models_dir: str | Path | None = None):
        # Chemin robuste: basé sur la location du fichier (stable en local + Docker)
        base_dir = Path(__file__).resolve().parents[1]  # .../fraud-api
        models_dir = Path(models_dir) if models_dir is not None else (base_dir / "models")

        model_path = models_dir / "model.joblib"
        config_path = models_dir / "config.json"
        features_path = models_dir / "features.json"

        if not model_path.exists():
            raise FileNotFoundError(f"Missing {model_path}")
        if not config_path.exists():
            raise FileNotFoundError(f"Missing {config_path}")
        if not features_path.exists():
            raise FileNotFoundError(f"Missing {features_path}")

        self.pipeline = joblib.load(model_path)

        with open(config_path, "r", encoding="utf-8") as f:
            self.config: dict[str, Any] = json.load(f)

        with open(features_path, "r", encoding="utf-8") as f:
            self.features: dict[str, Any] = json.load(f)

        # Config
        self.default_scenario: str = self.config["default_scenario"]
        self.thresholds: dict[str, float] = self.config["thresholds"]
        self.labels: dict[str, str] = self.config["labels"]

        # Contract
        self.required_features: list[str] = self.features["required"]

    def predict(self, data: dict[str, Any], scenario: str | None = None) -> dict[str, Any]:
        scenario = scenario or self.default_scenario

        if scenario not in self.thresholds:
            raise ValueError(f"Unknown scenario '{scenario}'. Allowed: {list(self.thresholds.keys())}")

        threshold = float(self.thresholds[scenario])

        # Ordre des colonnes explicite => stable.
        X = pd.DataFrame([data], columns=self.required_features)

        proba = float(self.pipeline.predict_proba(X)[0, 1])

        label = self.labels["fraud"] if proba >= threshold else self.labels["ok"]

        return {
            "label": label,
            "proba_fraud": proba,
            "threshold": threshold,
            "scenario": scenario,
        }

