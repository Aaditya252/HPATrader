"""Mock chain/social feed — port 8004."""

import time

from fastapi import FastAPI

from quant_os_common.kafka_bus import kafka_bus
from quant_os_common.pipeline import pipeline
from quant_os_common.store import store
from worker import attach_safety, make_snapshot, worker

app = FastAPI(title="mock-feed", version="0.1.0")


@app.get("/health")
def health():
    return {
        "status": "ok",
        "service": "mock-feed",
        "worker": worker.running,
        "store": store.mode,
        "redis": store.ping(),
        "kafka": kafka_bus.mode,
        "kafka_ok": kafka_bus.ping(),
    }


@app.post("/tick")
async def single_tick(iid: str = "sol:MOON", symbol: str = "MOON"):
    snap = make_snapshot(iid, symbol, int(time.time()) % 20)
    snap = await attach_safety(snap)
    prs, timing, trade = pipeline.run(snap)
    return {"prs": prs, "timing": timing, "trade": trade, "store": store.mode}


@app.post("/start")
async def start_feed(interval: float = 2.0):
    if worker.running:
        return {"status": "already_running", "store": store.mode}
    await worker.start(interval)
    return {"status": "started", "interval_sec": interval, "store": store.mode}


@app.post("/stop")
async def stop_feed():
    await worker.stop()
    return {"status": "stopped"}
