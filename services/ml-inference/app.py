"""ML inference + calibration — port 8007."""

import time

from fastapi import FastAPI
from pydantic import BaseModel

from quant_os_common.ml_scorer import get_model
from quant_os_common.models import TokenSnapshot
from quant_os_common.prs import PumpReadinessEngine
from quant_os_common.store import store

app = FastAPI(title="ml-inference", version="0.1.0")
model = get_model()
prs_engine = PumpReadinessEngine()


class ScoreRequest(BaseModel):
    snapshot: TokenSnapshot
    prev_prs: float | None = None


class ScoreResponse(BaseModel):
    prs: float
    p_pump_raw: float
    p_pump_calibrated: float
    features: dict
    model_version: int
    tier_hint: str


@app.get("/health")
def health():
    return {"status": "ok", "service": "ml-inference", "model_version": model.version}


@app.post("/score", response_model=ScoreResponse)
def score(req: ScoreRequest):
    pre = prs_engine.evaluate(req.snapshot, prev_prs=req.prev_prs)
    pred = model.predict(req.snapshot, pre.prs, req.prev_prs)
    tier = "T0"
    if pre.prs >= 65 and pred["p_pump_calibrated"] >= 0.7:
        tier = "T2"
    if pre.prs >= 85 and pred["p_pump_calibrated"] >= 0.99:
        tier = "T1"
    return ScoreResponse(
        prs=pre.prs,
        p_pump_raw=pred["p_pump_raw"],
        p_pump_calibrated=pred["p_pump_calibrated"],
        features=pred["features"],
        model_version=pred["model_version"],
        tier_hint=tier,
    )


@app.get("/metrics")
def metrics():
    """Calibration / drift placeholders for Layer 6."""
    rows = store.keys("prs")
    return {
        "tokens_scored": len(rows),
        "model_version": model.version,
        "brier_target": 0.12,
        "ts": time.time(),
    }
