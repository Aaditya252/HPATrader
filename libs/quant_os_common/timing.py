"""Timing engine — right-time buy/sell rules."""

from __future__ import annotations

from quant_os_common.models import PRSResult, PumpPhase, TimingPhase, TimingState, TokenSnapshot


class TimingEngine:
    """Livermore/Magee-style rules simplified for Phase 1."""

    def __init__(
        self,
        stop_pct: float = 0.10,
        target1_pct: float = 0.30,
        prs_watch_min: float = 35.0,
        prs_arm_min: float = 65.0,
    ):
        self.stop_pct = stop_pct
        self.target1_pct = target1_pct
        self.prs_watch_min = prs_watch_min
        self.prs_arm_min = prs_arm_min
        self._entry_prices: dict[str, float] = {}

    def evaluate(
        self,
        snap: TokenSnapshot,
        prs: PRSResult,
        prev: TimingState | None = None,
    ) -> TimingState:
        fired: list[str] = []
        phase = TimingPhase.FLAT
        enter = False
        exit_all = False
        exit_partial = False
        stop_price = None
        meta: dict = {}

        if prev:
            phase = prev.phase
            self._entry_prices.setdefault(snap.instrument_id, snap.pool.price)

        p = snap.pool
        price = p.price

        # State transitions from PRS
        if prs.prs >= self.prs_arm_min and prs.safety_pass:
            if phase == TimingPhase.FLAT:
                phase = TimingPhase.WATCH
                fired.append("W1_PRS_WATCH")
            if phase == TimingPhase.WATCH and prs.p_pump >= 0.7:
                phase = TimingPhase.ARMED
                fired.append("W2_PRS_ARMED")

        # E1 pivot break: volume Z + buy ratio
        pivot_break = p.volume_z_5m > 1.5 and p.buy_ratio_5m > 0.65
        # E4 anti-chase: spread not insane
        anti_chase_ok = p.spread_bps < 150
        # E3 ignition
        ignition = prs.phase.value in ("IGNITION", "PRE_PUMP") and p.buy_ratio_5m > 0.70

        if phase == TimingPhase.ARMED and anti_chase_ok and (pivot_break or ignition):
            if prs.tier in ("T1", "T2"):
                enter = True
                phase = TimingPhase.LONG
                self._entry_prices[snap.instrument_id] = price
                stop_price = price * (1 - self.stop_pct)
                fired.append("E1_PIVOT" if pivot_break else "E3_IGNITION")

        # In position exits
        entry = self._entry_prices.get(snap.instrument_id)
        if phase in (TimingPhase.LONG, TimingPhase.SCALE, TimingPhase.EXIT_PARTIAL) and entry:
            stop_price = entry * (1 - self.stop_pct)
            pnl_pct = (price - entry) / entry if entry else 0.0
            meta["pnl_pct"] = round(pnl_pct, 4)

            if price <= stop_price:
                exit_all = True
                phase = TimingPhase.FLAT
                fired.append("X1_HARD_STOP")
            elif pnl_pct >= self.target1_pct:
                exit_partial = True
                phase = TimingPhase.EXIT_PARTIAL
                fired.append("X3_TARGET1")
            elif prs.phase == PumpPhase.BLOW_OFF:
                exit_partial = True
                fired.append("X6_BLOW_OFF")
            elif prs.phase == PumpPhase.DECAY:
                exit_all = True
                phase = TimingPhase.FLAT
                fired.append("X5_PRS_DECAY")

        if snap.safety and not snap.safety.pass_safety:
            exit_all = True
            phase = TimingPhase.FLAT
            fired.append("X7_RUG_VETO")

        return TimingState(
            instrument_id=snap.instrument_id,
            phase=phase,
            enter_long=enter,
            exit_all=exit_all,
            exit_partial=exit_partial,
            stop_price=stop_price,
            fired_rules=fired,
            ts=snap.ts,
            meta=meta,
        )
