"""Pump Readiness service — port 8001."""

from fastapi import FastAPI

from quant_os_common.config import settings
from quant_os_common.models import PRSResult, TokenSnapshot
from quant_os_common.pipeline import pipeline
from quant_os_common.prs import PumpReadinessEngine

app = FastAPI(title="pump-readiness", version="0.1.0")
engine = PumpReadinessEngine()


@app.get("/health")
def health():
    from quant_os_common.store import store

    return {"status": "ok", "service": "pump-readiness", "store": store.mode}


@app.post("/evaluate", response_model=PRSResult)
def evaluate(snap: TokenSnapshot):
    prs, _, _ = pipeline.run(snap)
    return prs


@app.post("/evaluate-only", response_model=PRSResult)
def evaluate_only(snap: TokenSnapshot):
    from quant_os_common.store import store

    prev = store.get_prev_prs(snap.instrument_id)
    return engine.evaluate(
        snap,
        prev_prs=prev,
        tier1_threshold=settings.tier1_pump_threshold,
        tier1_prs_min=settings.tier1_prs_min,
        tier2_prs_min=settings.tier2_prs_min,
    )


@app.get("/prs/{instrument_id}")
def get_prs(instrument_id: str):
    from quant_os_common.store import store

    r = store.get("prs", instrument_id, PRSResult)
    if not r:
        return {"error": "not_found"}
    return r
