"""DexScreener chain ingest — port 8006."""

from fastapi import FastAPI

from quant_os_common.config import settings
from quant_os_common.kafka_bus import kafka_bus
from quant_os_common.store import store
from worker import worker

app = FastAPI(title="chain-ingest-dexscreener", version="0.1.0")


@app.get("/health")
def health():
    return {
        "status": "ok",
        "service": "chain-ingest-dexscreener",
        "source": "dexscreener",
        "chain": settings.dexscreener_chain,
        "store": store.mode,
        "kafka": kafka_bus.mode,
        **worker.stats,
    }


@app.post("/start")
async def start(interval: float | None = None):
    if worker.running:
        return {"status": "already_running", **worker.stats}
    await worker.start(interval)
    return {"status": "started", "interval_sec": interval or settings.dexscreener_poll_sec, **worker.stats}


@app.post("/stop")
async def stop():
    await worker.stop()
    return {"status": "stopped", **worker.stats}


@app.post("/discover")
async def discover_now():
    """Force token discovery from DexScreener boosts."""
    await worker._discover_if_needed()
    return worker.stats


@app.post("/poll")
async def poll_now():
    return await worker.poll_now()
