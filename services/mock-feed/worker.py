"""Mock feed worker — writes pipeline results to shared store + Redis pub/sub."""

from __future__ import annotations

import asyncio
import logging
import random
import time

from quant_os_common.models import PoolSnapshot, SocialVelocity, TokenSnapshot
from quant_os_common.pipeline import pipeline
from quant_os_common.safety_client import attach_safety
from quant_os_common.store import store

logger = logging.getLogger(__name__)

SYMBOLS = [
    ("sol:PEPE2", "PEPE2"),
    ("sol:WOJAK", "WOJAK"),
    ("sol:AI_CAT", "AI_CAT"),
    ("sol:HONEYPOT", "HONEYPOT"),
    ("sol:MOON", "MOON"),
]


def make_snapshot(iid: str, symbol: str, tick: int) -> TokenSnapshot:
    random.seed(hash(iid) + tick)
    base_liq = random.uniform(20_000, 500_000)
    pump_boost = tick * 3 if symbol == "MOON" else 0
    return TokenSnapshot(
        instrument_id=iid,
        symbol=symbol,
        pool=PoolSnapshot(
            instrument_id=iid,
            liquidity_usd=base_liq,
            buy_ratio_5m=min(0.95, 0.45 + tick * 0.03 + random.uniform(-0.05, 0.1)),
            volume_z_5m=random.uniform(-0.5, 2.5) + tick * 0.2 + pump_boost * 0.05,
            spread_bps=random.uniform(20, 120),
            price=random.uniform(0.00001, 0.01) * (1 + tick * 0.02),
            ts=time.time(),
        ),
        social=SocialVelocity(
            instrument_id=iid,
            mention_slope_5m=random.uniform(0, 5) + tick * 0.1,
            mention_slope_1h=random.uniform(0, 2),
            influencer_score=random.uniform(0, 0.8),
            ts=time.time(),
        ),
        smart_money_net_usd_15m=random.uniform(-10_000, 80_000) + tick * 2000,
        holder_growth_1h_pct=random.uniform(0, 15) + tick * 0.5,
        ts=time.time(),
    )


async def run_feed_loop(interval: float = 2.0, stop_event: asyncio.Event | None = None) -> None:
    tick = 0
    stop = stop_event or asyncio.Event()
    logger.info("Feed loop started (store=%s, interval=%ss)", store.mode, interval)
    while not stop.is_set():
        for iid, sym in SYMBOLS:
            snap = make_snapshot(iid, sym, tick)
            snap = await attach_safety(snap)
            pipeline.run(snap)
        tick += 1
        try:
            await asyncio.wait_for(stop.wait(), timeout=interval)
            break
        except asyncio.TimeoutError:
            continue
    logger.info("Feed loop stopped")


class FeedWorker:
    def __init__(self) -> None:
        self._task: asyncio.Task | None = None
        self._stop = asyncio.Event()

    @property
    def running(self) -> bool:
        return self._task is not None and not self._task.done()

    async def start(self, interval: float = 2.0) -> None:
        if self.running:
            return
        self._stop.clear()
        self._task = asyncio.create_task(run_feed_loop(interval, self._stop))

    async def stop(self) -> None:
        self._stop.set()
        if self._task:
            await self._task
            self._task = None


worker = FeedWorker()
