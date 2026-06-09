"""Redis store tests — uses fakeredis when available."""

import time

import pytest

from quant_os_common.models import PRSResult, PumpPhase
from quant_os_common.redis_store import RedisStore

fakeredis = pytest.importorskip("fakeredis")


@pytest.fixture
def redis_store():
    import fakeredis

    client = fakeredis.FakeRedis(decode_responses=False)
    store = RedisStore.__new__(RedisStore)
    store._client = client
    store._ttl = 3600
    store._available = True
    return store


def test_redis_set_get_prs(redis_store):
    prs = PRSResult(
        instrument_id="sol:TEST",
        prs=72.5,
        phase=PumpPhase.PRE_PUMP,
        p_pump=0.81,
        tier="T2",
        ts=time.time(),
    )
    redis_store.set("prs", "sol:TEST", prs, publish=False)
    out = redis_store.get("prs", "sol:TEST", PRSResult)
    assert out is not None
    assert out.prs == 72.5
    assert "sol:TEST" in redis_store.keys("prs")


def test_prev_prs_and_rank(redis_store):
    redis_store.set_prev_prs("sol:A", 50.0)
    redis_store.set_prev_prs("sol:B", 80.0)
    assert redis_store.get_prev_prs("sol:A") == 50.0
    prs = PRSResult(
        instrument_id="sol:A",
        prs=90.0,
        phase=PumpPhase.IGNITION,
        p_pump=0.95,
        tier="T1",
        ts=time.time(),
    )
    redis_store.set("prs", "sol:A", prs, publish=False)
    ranked = redis_store.ranked_instrument_ids()
    assert ranked[0] == "sol:A"


def test_publish(redis_store):
    ps = redis_store.pubsub()
    ps.get_message(timeout=0.1)  # consume subscribe ack
    redis_store.publish({"event": "test", "instrument_id": "sol:X"})
    msg = None
    for _ in range(5):
        msg = ps.get_message(ignore_subscribe_messages=True, timeout=0.5)
        if msg and msg.get("type") == "message":
            break
    assert msg is not None
    assert msg.get("type") == "message"
    ps.close()
