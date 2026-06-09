"""Rolling volume stats for volume Z-score on real feeds."""

from __future__ import annotations

import statistics
from collections import deque


class VolumeTracker:
    def __init__(self, window: int = 20) -> None:
        self._window = window
        self._history: dict[str, deque[float]] = {}

    def z_score(self, instrument_id: str, volume_m5: float) -> float:
        h = self._history.setdefault(instrument_id, deque(maxlen=self._window))
        if len(h) < 3:
            h.append(volume_m5)
            return 0.0
        mean = statistics.mean(h)
        stdev = statistics.stdev(h) if len(h) > 1 else 1.0
        h.append(volume_m5)
        if stdev < 1e-9:
            return 0.0
        return (volume_m5 - mean) / stdev
