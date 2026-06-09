"""Full tick pipeline: safety → ML → PRS → timing → store → paper execution."""

from __future__ import annotations

import logging

from quant_os_common.config import settings
from quant_os_common.execution import maybe_execute_paper
from quant_os_common.kafka_bus import kafka_bus
from quant_os_common.ml_scorer import get_model
from quant_os_common.models import PRSResult, RadarRow, TimingPhase, TimingState, TokenSnapshot
from quant_os_common.prs import PumpReadinessEngine
from quant_os_common.store import store
from quant_os_common.timing import TimingEngine

logger = logging.getLogger(__name__)


class TradingPipeline:
    def __init__(self) -> None:
        self.prs_engine = PumpReadinessEngine()
        self.timing_engine = TimingEngine()
        self._ml = get_model()

    def _apply_ml(self, snap: TokenSnapshot, prs_value: float, prev_prs: float | None) -> TokenSnapshot:
        pred = self._ml.predict(snap, prs_value, prev_prs)
        snap.p_pump_calibrated = pred["p_pump_calibrated"]
        return snap

    def run(self, snap: TokenSnapshot) -> tuple[PRSResult, TimingState, dict | None]:
        prev = store.get_prev_prs(snap.instrument_id)

        # Pre-score for feature context (quick heuristic pass)
        pre = self.prs_engine.evaluate(snap, prev_prs=prev)
        snap = self._apply_ml(snap, pre.prs, prev)

        prs = self.prs_engine.evaluate(
            snap,
            prev_prs=prev,
            tier1_threshold=settings.tier1_pump_threshold,
            tier1_prs_min=settings.tier1_prs_min,
            tier2_prs_min=settings.tier2_prs_min,
        )
        store.set_prev_prs(snap.instrument_id, prs.prs)

        prev_timing = store.get("timing", snap.instrument_id, TimingState)
        timing = self.timing_engine.evaluate(snap, prs, prev_timing)

        store.set("snapshots", snap.instrument_id, snap)
        store.set("prs", snap.instrument_id, prs)
        store.set("timing", snap.instrument_id, timing)

        row = self._radar_row(snap, prs, timing)
        kafka_bus.publish_pipeline(snap, prs, timing, row)

        trade = maybe_execute_paper(snap, prs, timing)
        return prs, timing, trade

    def _radar_row(
        self, snap: TokenSnapshot, prs: PRSResult, timing: TimingState
    ) -> RadarRow:
        return RadarRow(
            instrument_id=snap.instrument_id,
            symbol=snap.symbol,
            prs=prs.prs,
            phase=prs.phase,
            p_pump=prs.p_pump,
            tier=prs.tier,
            timing_phase=timing.phase,
            enter_long=timing.enter_long,
            safety_pass=prs.safety_pass,
            liquidity_usd=snap.pool.liquidity_usd,
        )

    def radar_rows(self) -> list[RadarRow]:
        rows: list[RadarRow] = []
        for iid in store.keys("prs"):
            prs = store.get("prs", iid, PRSResult)
            timing = store.get("timing", iid, TimingState)
            snap = store.get("snapshots", iid, TokenSnapshot)
            if not prs:
                continue
            if snap and timing:
                rows.append(self._radar_row(snap, prs, timing))
            else:
                rows.append(
                    RadarRow(
                        instrument_id=iid,
                        symbol=snap.symbol if snap else iid,
                        prs=prs.prs,
                        phase=prs.phase,
                        p_pump=prs.p_pump,
                        tier=prs.tier,
                        timing_phase=timing.phase if timing else TimingPhase.FLAT,
                        enter_long=timing.enter_long if timing else False,
                        safety_pass=prs.safety_pass,
                        liquidity_usd=snap.pool.liquidity_usd if snap else 0,
                    )
                )
        rows.sort(key=lambda r: r.prs, reverse=True)
        return rows


pipeline = TradingPipeline()
