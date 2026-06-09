"""Timing engine service — port 8002."""

from fastapi import FastAPI

from quant_os_common.models import TimingState, TokenSnapshot
from quant_os_common.pipeline import pipeline
from quant_os_common.store import store

app = FastAPI(title="timing-engine", version="0.1.0")


@app.get("/health")
def health():
    return {"status": "ok", "service": "timing-engine"}


@app.post("/evaluate", response_model=TimingState)
def evaluate(snap: TokenSnapshot):
    _, timing, _ = pipeline.run(snap)
    return timing


@app.get("/timing/{instrument_id}")
def get_timing(instrument_id: str):
    r = store.get("timing", instrument_id, TimingState)
    if not r:
        return {"error": "not_found"}
    return r
