"""Kafka/Redpanda event bus — sync produce, async consume."""

from __future__ import annotations

import asyncio
import atexit
import logging
import threading
from typing import Any

import orjson
from pydantic import BaseModel

from quant_os_common.config import settings
from quant_os_common.kafka_topics import (
    TOPIC_CHAIN_POOL,
    TOPIC_PIPELINE,
    TOPIC_PRS,
    TOPIC_RADAR,
    TOPIC_TIMING,
)
from quant_os_common.models import PRSResult, RadarRow, TimingState, TokenSnapshot

logger = logging.getLogger(__name__)


def _serialize(value: dict[str, Any] | BaseModel) -> bytes:
    if isinstance(value, BaseModel):
        return orjson.dumps(value.model_dump(mode="json"))
    return orjson.dumps(value)


class _NoOpBus:
    mode = "disabled"

    def ping(self) -> bool:
        return False

    def publish_pipeline(
        self,
        snap: TokenSnapshot,
        prs: PRSResult,
        timing: TimingState,
        radar_row: RadarRow | None = None,
    ) -> None:
        pass

    async def consume_radar_events(self, queue: asyncio.Queue[str]) -> None:
        await asyncio.Future()  # never completes


class _KafkaBusImpl:
    mode = "kafka"

    def __init__(self, bootstrap: str) -> None:
        self._bootstrap = bootstrap
        self._producer = None
        self._available: bool | None = None
        self._lock = threading.Lock()

    def _ensure_producer(self):
        if self._producer is not None:
            return self._producer
        with self._lock:
            if self._producer is not None:
                return self._producer
            try:
                from kafka import KafkaProducer

                self._producer = KafkaProducer(
                    bootstrap_servers=self._bootstrap,
                    value_serializer=_serialize,
                    key_serializer=lambda k: k.encode("utf-8") if k else None,
                    acks=1,
                    linger_ms=5,
                    retries=2,
                )
                # probe
                self._producer.bootstrap_connected()
                self._available = True
                logger.info("Kafka producer connected: %s", self._bootstrap)
            except Exception as e:
                logger.warning("Kafka producer failed (%s)", e)
                self._producer = None
                self._available = False
            return self._producer

    def ping(self) -> bool:
        if self._available is False:
            return False
        p = self._ensure_producer()
        if p is None:
            return False
        try:
            return bool(p.bootstrap_connected())
        except Exception:
            return False

    def _send(self, topic: str, key: str, payload: dict[str, Any] | BaseModel) -> None:
        p = self._ensure_producer()
        if p is None:
            return
        try:
            p.send(topic, key=key, value=payload)
        except Exception as e:
            logger.warning("Kafka send failed topic=%s: %s", topic, e)

    def publish_pipeline(
        self,
        snap: TokenSnapshot,
        prs: PRSResult,
        timing: TimingState,
        radar_row: RadarRow | None = None,
    ) -> None:
        iid = snap.instrument_id
        self._send(TOPIC_CHAIN_POOL, iid, snap.pool)
        self._send(TOPIC_PRS, iid, prs)
        self._send(TOPIC_TIMING, iid, timing)
        self._send(
            TOPIC_PIPELINE,
            iid,
            {
                "instrument_id": iid,
                "snapshot": snap.model_dump(mode="json"),
                "prs": prs.model_dump(mode="json"),
                "timing": timing.model_dump(mode="json"),
            },
        )
        if radar_row:
            self._send(TOPIC_RADAR, iid, radar_row)

    def flush(self) -> None:
        if self._producer:
            try:
                self._producer.flush(timeout=2.0)
            except Exception:
                pass

    def close(self) -> None:
        if self._producer:
            try:
                self._producer.close(timeout=2.0)
            except Exception:
                pass
            self._producer = None

    async def consume_radar_events(self, queue: asyncio.Queue[str]) -> None:
        """Push instrument_id to queue on PRS/timing/radar topics."""
        try:
            from aiokafka import AIOKafkaConsumer
        except ImportError:
            logger.warning("aiokafka not installed; Kafka consumer disabled")
            return

        consumer = AIOKafkaConsumer(
            TOPIC_PRS,
            TOPIC_TIMING,
            TOPIC_RADAR,
            bootstrap_servers=self._bootstrap,
            group_id="quant-os-api-gateway",
            auto_offset_reset="latest",
            enable_auto_commit=True,
        )
        await consumer.start()
        logger.info("Kafka consumer started on %s", self._bootstrap)
        try:
            async for msg in consumer:
                key = msg.key.decode("utf-8") if msg.key else ""
                if key:
                    await queue.put(key)
                else:
                    await queue.put("tick")
        except asyncio.CancelledError:
            raise
        finally:
            await consumer.stop()


class _BusHolder:
    def __init__(self) -> None:
        self._impl: _NoOpBus | _KafkaBusImpl | None = None
        self._mode = "disabled"

    def _ensure(self) -> _NoOpBus | _KafkaBusImpl:
        if self._impl is not None:
            return self._impl
        if settings.use_kafka:
            impl = _KafkaBusImpl(settings.kafka_bootstrap)
            if impl.ping():
                self._impl = impl
                self._mode = "kafka"
                atexit.register(impl.close)
                return impl
            impl.close()
            logger.warning("USE_KAFKA=true but broker unreachable; Kafka disabled")
        self._impl = _NoOpBus()
        self._mode = "disabled"
        return self._impl

    @property
    def mode(self) -> str:
        self._ensure()
        return self._mode

    def ping(self) -> bool:
        return self._ensure().ping()

    def publish_pipeline(
        self,
        snap: TokenSnapshot,
        prs: PRSResult,
        timing: TimingState,
        radar_row: RadarRow | None = None,
    ) -> None:
        self._ensure().publish_pipeline(snap, prs, timing, radar_row)

    async def consume_radar_events(self, queue: asyncio.Queue[str]) -> None:
        impl = self._ensure()
        if isinstance(impl, _KafkaBusImpl):
            await impl.consume_radar_events(queue)


kafka_bus = _BusHolder()
