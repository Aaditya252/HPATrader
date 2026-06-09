"""DexScreener ingest worker — real Solana memecoin pairs."""

from __future__ import annotations

import asyncio
import logging
import time

from quant_os_common.config import settings
from quant_os_common.dexscreener_client import DexScreenerClient
from quant_os_common.pipeline import pipeline
from quant_os_common.safety_client import attach_safety
from quant_os_common.store import store

logger = logging.getLogger(__name__)


class DexIngestWorker:
    def __init__(self) -> None:
        self._client = DexScreenerClient()
        self._task: asyncio.Task | None = None
        self._stop = asyncio.Event()
        self._watchlist: list[str] = []
        self._last_discover = 0.0
        self._ticks = 0
        self._last_error: str | None = None

    @property
    def running(self) -> bool:
        return self._task is not None and not self._task.done()

    @property
    def stats(self) -> dict:
        return {
            "running": self.running,
            "watchlist_size": len(self._watchlist),
            "ticks": self._ticks,
            "last_error": self._last_error,
            "chain": settings.dexscreener_chain,
        }

    async def _discover_if_needed(self) -> None:
        now = time.time()
        if self._watchlist and (now - self._last_discover) < settings.dexscreener_discover_sec:
            return
        try:
            snaps = await self._client.discover_and_fetch()
            if snaps:
                self._watchlist = [s.instrument_id.split(":", 1)[-1] for s in snaps]
                self._last_discover = now
                logger.info("discovered %d tokens", len(self._watchlist))
            elif not self._watchlist:
                self._last_error = "discovery returned empty"
        except Exception as e:
            self._last_error = str(e)
            logger.exception("discovery failed")

    async def _poll_once(self) -> int:
        await self._discover_if_needed()
        if not self._watchlist:
            return 0
        try:
            snaps = await self._client.fetch_token_snapshots(self._watchlist)
            count = 0
            for snap in snaps:
                snap = await attach_safety(snap)
                pipeline.run(snap)
                count += 1
            self._last_error = None
            return count
        except Exception as e:
            self._last_error = str(e)
            logger.exception("poll failed")
            return 0

    async def _loop(self, interval: float) -> None:
        logger.info(
            "DexScreener ingest started chain=%s interval=%ss store=%s",
            settings.dexscreener_chain,
            interval,
            store.mode,
        )
        while not self._stop.is_set():
            n = await self._poll_once()
            self._ticks += 1
            if n:
                logger.debug("polled %d snapshots", n)
            try:
                await asyncio.wait_for(self._stop.wait(), timeout=interval)
                break
            except asyncio.TimeoutError:
                continue
        logger.info("DexScreener ingest stopped")

    async def start(self, interval: float | None = None) -> None:
        if self.running:
            return
        self._stop.clear()
        iv = interval or settings.dexscreener_poll_sec
        self._task = asyncio.create_task(self._loop(iv))

    async def stop(self) -> None:
        self._stop.set()
        if self._task:
            await self._task
            self._task = None

    async def poll_now(self) -> dict:
        n = await self._poll_once()
        return {"processed": n, "watchlist": len(self._watchlist), **self.stats}


worker = DexIngestWorker()
