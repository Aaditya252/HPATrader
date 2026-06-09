"""API Gateway + Pump Radar — port 8080."""

from __future__ import annotations

import asyncio
from contextlib import asynccontextmanager
from pathlib import Path

import httpx
import orjson
from fastapi import FastAPI, Query
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse, StreamingResponse
from fastapi.staticfiles import StaticFiles

from quant_os_common.config import settings
from quant_os_common.execution import portfolio_summary
from quant_os_common.kafka_bus import kafka_bus
from quant_os_common.kafka_topics import ALL_TOPICS
from quant_os_common.models import PRSResult, RadarRow, TimingState, TokenSnapshot
from quant_os_common.paper_portfolio import get_portfolio
from quant_os_common.pipeline import pipeline
from quant_os_common.store import store

_ROOT = Path(__file__).resolve().parents[2]
_UI_LEGACY = _ROOT / "ui" / "pump-radar.html"
_UI_REACT_DIST = _ROOT / "ui" / "pump-radar-app" / "dist"


@asynccontextmanager
async def lifespan(app: FastAPI):
    app.state.radar_events: asyncio.Queue[str] = asyncio.Queue(maxsize=256)
    app.state.kafka_task = None
    app.state.feed_task = None
    if settings.use_kafka and kafka_bus.ping():
        app.state.kafka_task = asyncio.create_task(
            kafka_bus.consume_radar_events(app.state.radar_events)
        )
    # Without Redis, each process has its own memory — run feed inside gateway.
    if store.mode == "memory":
        import sys

        sys.path.insert(0, str(_ROOT / "services" / "mock-feed"))
        from worker import worker as mock_worker  # noqa: E402

        await mock_worker.start(interval=2.0)
        app.state.feed_task = mock_worker
    yield
    if app.state.feed_task:
        await app.state.feed_task.stop()
    if app.state.kafka_task:
        app.state.kafka_task.cancel()
        try:
            await app.state.kafka_task
        except asyncio.CancelledError:
            pass


app = FastAPI(title="Quant Trading OS API", version="0.1.0", lifespan=lifespan)
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)

if _UI_REACT_DIST.exists():
    app.mount("/app", StaticFiles(directory=_UI_REACT_DIST, html=True), name="react-app")


def _radar_payload() -> str:
    rows = pipeline.radar_rows()
    return orjson.dumps([r.model_dump(mode="json") for r in rows]).decode()


def _prices() -> dict[str, float]:
    prices = {}
    for iid in store.keys("snapshots"):
        s = store.get("snapshots", iid, TokenSnapshot)
        if s:
            prices[iid] = s.pool.price
    return prices


@app.get("/")
def root():
    if _UI_REACT_DIST.exists():
        return FileResponse(_UI_REACT_DIST / "index.html")
    if _UI_LEGACY.exists():
        return FileResponse(_UI_LEGACY)
    return {"message": "Build UI: cd ui/pump-radar-app && npm run build", "docs": "/docs"}


@app.get("/health")
def health():
    return {
        "status": "ok",
        "service": "api-gateway",
        "store": store.mode,
        "redis_ok": store.ping(),
        "kafka": kafka_bus.mode,
        "kafka_ok": kafka_bus.ping(),
        "feed_mode": settings.feed_mode,
        "auto_trade": settings.auto_trade_enabled,
        "ui": "react" if _UI_REACT_DIST.exists() else "legacy",
        "topics": list(ALL_TOPICS),
        "tokens_tracked": len(store.keys("prs")),
        "portfolio": portfolio_summary(_prices()),
    }


@app.get("/radar", response_model=list[RadarRow])
def radar():
    return pipeline.radar_rows()


@app.get("/radar/stream")
async def radar_stream():
    async def event_generator():
        ps = store.pubsub()
        queue: asyncio.Queue[str] = app.state.radar_events
        use_kafka = settings.use_kafka and kafka_bus.mode == "kafka"
        tick = 0
        while True:
            triggered = False
            if use_kafka:
                try:
                    await asyncio.wait_for(queue.get(), timeout=0.3)
                    triggered = True
                except asyncio.TimeoutError:
                    pass
            if ps is not None:
                loop = asyncio.get_event_loop()

                def get_message():
                    return ps.get_message(ignore_subscribe_messages=True, timeout=0.05)

                try:
                    msg = await loop.run_in_executor(None, get_message)
                    if msg and msg.get("type") == "message":
                        triggered = True
                except Exception:
                    pass
            tick += 1
            if triggered or tick % 10 == 0 or (not use_kafka and ps is None):
                payload = _radar_payload()
                port = portfolio_summary(_prices())
                wrap = orjson.dumps({"radar": orjson.loads(payload), "portfolio": port}).decode()
                yield f"data: {wrap}\n\n"
            await asyncio.sleep(0.2 if use_kafka else 2.0)

    return StreamingResponse(
        event_generator(),
        media_type="text/event-stream",
        headers={"Cache-Control": "no-cache", "Connection": "keep-alive"},
    )


@app.get("/portfolio")
def portfolio():
    p = get_portfolio()
    return {
        **portfolio_summary(_prices()),
        "positions": [x.model_dump() for x in p.positions],
        "recent_fills": [x.model_dump() for x in p.fills[-30:]],
    }


@app.get("/token/{instrument_id}")
def token_detail(instrument_id: str):
    return {
        "snapshot": store.get("snapshots", instrument_id, TokenSnapshot),
        "prs": store.get("prs", instrument_id, PRSResult),
        "timing": store.get("timing", instrument_id, TimingState),
    }


@app.post("/ingest")
async def ingest(snap: TokenSnapshot):
    from quant_os_common.safety_client import attach_safety

    snap = await attach_safety(snap)
    prs, timing, trade = pipeline.run(snap)
    return {
        "prs": prs,
        "timing": timing,
        "trade": trade,
        "store": store.mode,
        "kafka": kafka_bus.mode,
    }


@app.post("/feed/start")
async def start_feed(source: str | None = Query(None)):
    mode = (source or settings.feed_mode).lower()
    out: dict = {"mode": mode, "started": []}
    async with httpx.AsyncClient(timeout=15.0) as client:
        if mode in ("mock", "both"):
            r = await client.post(f"{settings.mock_feed_url}/start")
            out["mock"] = r.json()
            out["started"].append("mock")
        if mode in ("dexscreener", "dex", "both"):
            r = await client.post(f"{settings.chain_ingest_url}/start")
            out["dexscreener"] = r.json()
            out["started"].append("dexscreener")
    return out


@app.post("/feed/stop")
async def stop_feed(source: str | None = Query(None)):
    mode = (source or settings.feed_mode).lower()
    out: dict = {"mode": mode, "stopped": []}
    async with httpx.AsyncClient(timeout=10.0) as client:
        if mode in ("mock", "both"):
            r = await client.post(f"{settings.mock_feed_url}/stop")
            out["mock"] = r.json()
            out["stopped"].append("mock")
        if mode in ("dexscreener", "dex", "both"):
            r = await client.post(f"{settings.chain_ingest_url}/stop")
            out["dexscreener"] = r.json()
            out["stopped"].append("dexscreener")
    return out


@app.post("/portfolio/reset")
async def reset_portfolio():
    async with httpx.AsyncClient(timeout=5.0) as client:
        r = await client.post(f"{settings.dex_executor_url}/reset")
        return r.json()
