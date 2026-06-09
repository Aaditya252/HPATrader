"""Calibrated P(pump) scorer — Phase 5."""

from __future__ import annotations

import json
import math
from pathlib import Path

from quant_os_common.ml_features import extract_with_prs
from quant_os_common.models import TokenSnapshot

_DEFAULT_MODEL = Path(__file__).resolve().parents[2] / "models" / "pump_model.json"


def _sigmoid(x: float) -> float:
    if x >= 0:
        z = math.exp(-x)
        return 1 / (1 + z)
    z = math.exp(x)
    return z / (1 + z)


def _logit(p: float) -> float:
    p = max(1e-6, min(1 - 1e-6, p))
    return math.log(p / (1 - p))


class PumpModel:
    def __init__(self, path: Path | None = None) -> None:
        path = path or _DEFAULT_MODEL
        with open(path, encoding="utf-8") as f:
            cfg = json.load(f)
        self.feature_names: list[str] = cfg["feature_names"]
        self.weights: list[float] = cfg["weights"]
        self.bias: float = cfg["bias"]
        self.platt_a: float = cfg.get("platt_a", 1.0)
        self.platt_b: float = cfg.get("platt_b", 0.0)
        self.base_rate: float = cfg.get("base_rate", 0.1)
        self.version: int = cfg.get("version", 1)

    def raw_score(self, features: list[float]) -> float:
        z = sum(w * x for w, x in zip(self.weights, features)) + self.bias
        return _sigmoid(z)

    def calibrate(self, p_raw: float) -> float:
        logit = _logit(p_raw)
        p_platt = _sigmoid(self.platt_a * logit + self.platt_b)
        # Shrink extreme predictions toward base rate (Kahneman)
        shrink = 0.15
        return max(0.0, min(1.0, p_platt * (1 - shrink) + self.base_rate * shrink))

    def predict(self, snap: TokenSnapshot, prs: float, prev_prs: float | None) -> dict:
        feats = extract_with_prs(snap, prs, prev_prs)
        p_raw = self.raw_score(feats)
        p_cal = self.calibrate(p_raw)
        return {
            "p_pump_raw": round(p_raw, 4),
            "p_pump_calibrated": round(p_cal, 4),
            "features": dict(zip(self.feature_names, [round(x, 4) for x in feats])),
            "model_version": self.version,
        }


_model: PumpModel | None = None


def get_model() -> PumpModel:
    global _model
    if _model is None:
        _model = PumpModel()
    return _model
