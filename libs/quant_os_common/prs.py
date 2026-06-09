"""Pump Readiness Score engine — 0-100 scale."""

from __future__ import annotations

from quant_os_common.models import PRSResult, PumpPhase, SafetyReport, TokenSnapshot


def _clamp(x: float, lo: float = 0.0, hi: float = 100.0) -> float:
    return max(lo, min(hi, x))


def _phase_from_prs(prs: float, slope: float = 0.0) -> PumpPhase:
    if slope < -2:
        return PumpPhase.DECAY
    if prs >= 95:
        return PumpPhase.BLOW_OFF
    if prs >= 85:
        return PumpPhase.IGNITION
    if prs >= 65:
        return PumpPhase.PRE_PUMP
    if prs >= 40:
        return PumpPhase.ACCUMULATION
    if prs >= 20:
        return PumpPhase.DORMANT
    return PumpPhase.DORMANT


class PumpReadinessEngine:
    """Weighted ensemble per architecture docs."""

    WEIGHTS = {
        "onchain": 0.35,
        "social": 0.25,
        "micro": 0.30,
        "wyckoff": 0.10,
    }

    def score_onchain(self, snap: TokenSnapshot) -> float:
        smart = _clamp(snap.smart_money_net_usd_15m / 50_000 * 50)
        holders = _clamp(snap.holder_growth_1h_pct * 5)
        safety = snap.safety
        lp = 50.0
        if safety:
            lp = _clamp(safety.lp_locked_pct)
            if safety.rug_score > 0.3:
                lp *= 0.3
        return _clamp(smart * 0.4 + holders * 0.35 + lp * 0.25)

    def score_social(self, snap: TokenSnapshot) -> float:
        s = snap.social
        if not s:
            return 0.0
        v5 = _clamp(s.mention_slope_5m * 20)
        v1 = _clamp(s.mention_slope_1h * 10)
        inf = _clamp(s.influencer_score * 100)
        return _clamp(v5 * 0.5 + v1 * 0.3 + inf * 0.2)

    def score_micro(self, snap: TokenSnapshot) -> float:
        p = snap.pool
        vol = _clamp((p.volume_z_5m + 2) * 25)
        imb = _clamp((p.buy_ratio_5m - 0.5) * 200)
        spread_penalty = _clamp(100 - p.spread_bps)
        return _clamp(vol * 0.4 + imb * 0.4 + spread_penalty * 0.2)

    def score_wyckoff(self, snap: TokenSnapshot) -> float:
        """Accumulation proxy: volume up, price not extended."""
        p = snap.pool
        if p.volume_z_5m > 1.0 and p.buy_ratio_5m > 0.55:
            return _clamp(40 + p.volume_z_5m * 15)
        return _clamp(p.volume_z_5m * 10)

    def safety_veto(self, safety: SafetyReport | None) -> bool:
        if not safety:
            return True
        if safety.honeypot or safety.dev_sold:
            return False
        if safety.sell_tax_pct > 10:
            return False
        if safety.top10_holder_pct > 85:
            return False
        if safety.rug_score > 0.5:
            return False
        return safety.pass_safety

    def compute_p_pump(self, prs: float, snap: TokenSnapshot) -> float:
        if snap.p_pump_calibrated is not None:
            return max(0.0, min(1.0, snap.p_pump_calibrated))
        base = prs / 100.0 * 0.7 + (snap.pool.buy_ratio_5m - 0.5) * 0.6
        if snap.pool.liquidity_usd < 10_000:
            base *= 0.5
        return max(0.0, min(1.0, base))

    def evaluate(
        self,
        snap: TokenSnapshot,
        prev_prs: float | None = None,
        tier1_threshold: float = 0.99,
        tier1_prs_min: float = 85.0,
        tier2_prs_min: float = 65.0,
    ) -> PRSResult:
        if not self.safety_veto(snap.safety):
            return PRSResult(
                instrument_id=snap.instrument_id,
                prs=0.0,
                phase=PumpPhase.DORMANT,
                subscores={"veto": 0.0},
                p_pump=0.0,
                tier="T0",
                safety_pass=False,
                ts=snap.ts,
            )

        sub = {
            "onchain": self.score_onchain(snap),
            "social": self.score_social(snap),
            "micro": self.score_micro(snap),
            "wyckoff": self.score_wyckoff(snap),
        }
        prs = sum(sub[k] * self.WEIGHTS[k] for k in self.WEIGHTS)
        prs = _clamp(prs)

        slope = 0.0
        if prev_prs is not None:
            slope = prs - prev_prs
        phase = _phase_from_prs(prs, slope)
        p_pump = self.compute_p_pump(prs, snap)

        tier = "T0"
        if prs >= tier2_prs_min and p_pump >= 0.7:
            tier = "T2"
        if prs >= tier1_prs_min and p_pump >= tier1_threshold:
            tier = "T1"

        return PRSResult(
            instrument_id=snap.instrument_id,
            prs=round(prs, 2),
            phase=phase,
            subscores={k: round(v, 2) for k, v in sub.items()},
            p_pump=round(p_pump, 4),
            tier=tier,
            safety_pass=True,
            ts=snap.ts,
        )
