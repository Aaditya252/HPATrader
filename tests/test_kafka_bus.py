"""Kafka bus unit tests (no broker required)."""

import time

from quant_os_common.kafka_topics import ALL_TOPICS, TOPIC_PRS, TOPIC_TIMING
from quant_os_common.models import (
    PoolSnapshot,
    PRSResult,
    PumpPhase,
    RadarRow,
    TimingPhase,
    TimingState,
    TokenSnapshot,
)


def test_topics_defined():
    assert TOPIC_PRS == "pump.prs.v1"
    assert TOPIC_TIMING == "timing.v1"
    assert len(ALL_TOPICS) >= 4


def test_pipeline_publishes_without_kafka():
    from quant_os_common.kafka_bus import _NoOpBus, kafka_bus
    from quant_os_common.pipeline import TradingPipeline

    # Force noop for test
    kafka_bus._impl = _NoOpBus()
    kafka_bus._mode = "disabled"

    p = TradingPipeline()
    snap = TokenSnapshot(
        instrument_id="sol:KAFKA_TEST",
        symbol="TEST",
        pool=PoolSnapshot(
            instrument_id="sol:KAFKA_TEST",
            liquidity_usd=100_000,
            price=0.01,
            buy_ratio_5m=0.7,
            volume_z_5m=1.5,
            ts=time.time(),
        ),
        ts=time.time(),
    )
    prs, timing, _ = p.run(snap)
    assert prs.prs > 0
    row = p._radar_row(snap, prs, timing)
    assert isinstance(row, RadarRow)
    assert row.tier in ("T0", "T1", "T2")


def test_serialize_pipeline_payload():
    from quant_os_common.kafka_bus import _serialize

    prs = PRSResult(
        instrument_id="sol:X",
        prs=80,
        phase=PumpPhase.PRE_PUMP,
        p_pump=0.8,
        tier="T2",
        ts=time.time(),
    )
    raw = _serialize(prs)
    assert b"instrument_id" in raw
