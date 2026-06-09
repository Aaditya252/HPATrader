"""State store — memory (Phase 1) or Redis (Phase 2)."""

from __future__ import annotations

import logging
import threading
from typing import Protocol, TypeVar, runtime_checkable

from pydantic import BaseModel

from quant_os_common.config import settings

logger = logging.getLogger(__name__)

T = TypeVar("T", bound=BaseModel)


@runtime_checkable
class StateStore(Protocol):
    def set(self, namespace: str, key: str, value: BaseModel, *, publish: bool = True) -> None: ...
    def get(self, namespace: str, key: str, model: type[T]) -> T | None: ...
    def keys(self, namespace: str) -> list[str]: ...
    def get_prev_prs(self, instrument_id: str) -> float | None: ...
    def set_prev_prs(self, instrument_id: str, prs: float) -> None: ...
    def publish(self, message: dict) -> None: ...
    def ping(self) -> bool: ...


class MemoryStore:
    def __init__(self) -> None:
        self._lock = threading.RLock()
        self._data: dict[str, dict] = {}
        self._prev_prs: dict[str, float] = {}
        self._subscribers: list = []

    def ping(self) -> bool:
        return True

    def set(self, namespace: str, key: str, value: BaseModel, *, publish: bool = True) -> None:
        with self._lock:
            self._data.setdefault(namespace, {})[key] = value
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
        with self._lock:
            raw = self._data.get(namespace, {}).get(key)
            if raw is None:
                return None
            return model.model_validate(raw) if isinstance(raw, dict) else raw

    def keys(self, namespace: str) -> list[str]:
        with self._lock:
            return list(self._data.get(namespace, {}).keys())

    def get_prev_prs(self, instrument_id: str) -> float | None:
        return self._prev_prs.get(instrument_id)

    def set_prev_prs(self, instrument_id: str, prs: float) -> None:
        self._prev_prs[instrument_id] = prs

    def publish(self, message: dict) -> None:
        pass  # no cross-process bus in memory mode


class _StoreHolder:
    """Lazy singleton with Redis fallback to memory."""

    def __init__(self) -> None:
        self._impl: StateStore | None = None
        self._mode: str = "memory"

    def _ensure(self) -> StateStore:
        if self._impl is not None:
            return self._impl
        if settings.use_redis:
            try:
                from quant_os_common.redis_store import RedisStore

                redis_store = RedisStore(settings.redis_url)
                if redis_store.ping():
                    self._impl = redis_store
                    self._mode = "redis"
                    logger.info("Using Redis store at %s", settings.redis_url)
                    return self._impl
                logger.warning("USE_REDIS=true but Redis unreachable; falling back to memory")
            except Exception as e:
                logger.warning("Redis init failed (%s); using memory", e)
        self._impl = MemoryStore()
        self._mode = "memory"
        return self._impl

    @property
    def mode(self) -> str:
        self._ensure()
        return self._mode

    def ping(self) -> bool:
        return self._ensure().ping()

    def set(self, namespace: str, key: str, value: BaseModel, *, publish: bool = True) -> None:
        self._ensure().set(namespace, key, value, publish=publish)

    def get(self, namespace: str, key: str, model: type[T]) -> T | None:
        return self._ensure().get(namespace, key, model)

    def keys(self, namespace: str) -> list[str]:
        impl = self._ensure()
        if hasattr(impl, "ranked_instrument_ids") and namespace == "prs":
            return impl.ranked_instrument_ids()  # type: ignore
        return impl.keys(namespace)

    def get_prev_prs(self, instrument_id: str) -> float | None:
        return self._ensure().get_prev_prs(instrument_id)

    def set_prev_prs(self, instrument_id: str, prs: float) -> None:
        self._ensure().set_prev_prs(instrument_id, prs)

    def publish(self, message: dict) -> None:
        self._ensure().publish(message)

    def pubsub(self):
        impl = self._ensure()
        if hasattr(impl, "pubsub"):
            return impl.pubsub()  # type: ignore
        return None


store = _StoreHolder()
