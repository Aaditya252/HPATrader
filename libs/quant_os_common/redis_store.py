"""Redis-backed state + pub/sub (Phase 2)."""

from __future__ import annotations

import logging
from typing import TypeVar

import orjson
from pydantic import BaseModel
from redis import Redis
from redis.exceptions import RedisError

logger = logging.getLogger(__name__)

T = TypeVar("T", bound=BaseModel)

CHANNEL_EVENTS = "qtos:events"
KEY_INDEX = "qtos:index:instruments"
KEY_RANK = "qtos:prs:rank"
KEY_PREV_PRS = "qtos:meta:prev_prs"
DEFAULT_TTL_SEC = 86400  # 24h


def _key(namespace: str, key: str) -> str:
    return f"qtos:{namespace}:{key}"


class RedisStore:
    def __init__(self, url: str, ttl_sec: int = DEFAULT_TTL_SEC) -> None:
        self._client = Redis.from_url(url, decode_responses=False)
        self._ttl = ttl_sec
        self._available: bool | None = None

    def ping(self) -> bool:
        try:
            self._client.ping()
            self._available = True
            return True
        except RedisError as e:
            logger.warning("Redis ping failed: %s", e)
            self._available = False
            return False

    @property
    def available(self) -> bool:
        if self._available is None:
            return self.ping()
        return self._available

    def _serialize(self, value: BaseModel) -> bytes:
        return orjson.dumps(value.model_dump(mode="json"))

    def _deserialize(self, raw: bytes | None, model: type[T]) -> T | None:
        if raw is None:
            return None
        return model.model_validate(orjson.loads(raw))

    def set(self, namespace: str, key: str, value: BaseModel, *, publish: bool = True) -> None:
        rkey = _key(namespace, key)
        pipe = self._client.pipeline()
        pipe.set(rkey, self._serialize(value), ex=self._ttl)
        if namespace == "prs":
            pipe.sadd(KEY_INDEX, key)
            prs_val = getattr(value, "prs", 0)
            pipe.zadd(KEY_RANK, {key: float(prs_val)})
        pipe.execute()
        if publish:
            self.publish(
                {
                    "event": "update",
                    "namespace": namespace,
                    "instrument_id": key,
                    "ts": getattr(value, "ts", None),
                }
            )

    def get(self, namespace: str, key: str, model: type[T]) -> T | None:
        return self._deserialize(self._client.get(_key(namespace, key)), model)

    def keys(self, namespace: str) -> list[str]:
        if namespace == "prs":
            members = self._client.smembers(KEY_INDEX)
            return [m.decode() if isinstance(m, bytes) else m for m in members]
        found: list[str] = []
        cursor = 0
        pattern = f"qtos:{namespace}:*"
        while True:
            cursor, batch = self._client.scan(cursor, match=pattern, count=100)
            for full in batch:
                s = full.decode() if isinstance(full, bytes) else full
                found.append(s.split(":", 2)[-1])
            if cursor == 0:
                break
        return found

    def ranked_instrument_ids(self, limit: int = 100) -> list[str]:
        raw = self._client.zrevrange(KEY_RANK, 0, limit - 1)
        return [r.decode() if isinstance(r, bytes) else r for r in raw]

    def get_prev_prs(self, instrument_id: str) -> float | None:
        raw = self._client.hget(KEY_PREV_PRS, instrument_id)
        if raw is None:
            return None
        return float(raw.decode() if isinstance(raw, bytes) else raw)

    def set_prev_prs(self, instrument_id: str, prs: float) -> None:
        self._client.hset(KEY_PREV_PRS, instrument_id, str(prs))

    def publish(self, message: dict) -> None:
        self._client.publish(CHANNEL_EVENTS, orjson.dumps(message))

    def pubsub(self):
        ps = self._client.pubsub()
        ps.subscribe(CHANNEL_EVENTS)
        return ps
