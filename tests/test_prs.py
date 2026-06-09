import time

from quant_os_common.models import PoolSnapshot, SafetyReport, TokenSnapshot
from quant_os_common.prs import PumpReadinessEngine


def test_prs_high_momentum():
    engine = PumpReadinessEngine()
    snap = TokenSnapshot(
        instrument_id="sol:TEST",
        symbol="TEST",
        pool=PoolSnapshot(
            instrument_id="sol:TEST",
            liquidity_usd=200_000,
            buy_ratio_5m=0.75,
            volume_z_5m=2.5,
            spread_bps=40,
            price=0.001,
            ts=time.time(),
        ),
        smart_money_net_usd_15m=60_000,
        holder_growth_1h_pct=12,
        safety=SafetyReport(
            instrument_id="sol:TEST",
            lp_locked_pct=90,
            pass_safety=True,
            ts=time.time(),
        ),
        ts=time.time(),
    )
    r = engine.evaluate(snap, tier1_threshold=0.99, tier1_prs_min=85)
    assert r.prs > 50
    assert r.safety_pass


def test_safety_veto():
    engine = PumpReadinessEngine()
    snap = TokenSnapshot(
        instrument_id="sol:RUG",
        symbol="HONEYPOT",
        pool=PoolSnapshot(
            instrument_id="sol:RUG",
            liquidity_usd=50_000,
            buy_ratio_5m=0.9,
            volume_z_5m=3,
            price=0.001,
            ts=time.time(),
        ),
        safety=SafetyReport(
            instrument_id="sol:RUG",
            honeypot=True,
            pass_safety=False,
            ts=time.time(),
        ),
        ts=time.time(),
    )
    r = engine.evaluate(snap)
    assert r.prs == 0
    assert not r.safety_pass


def test_pipeline_integration():
    from quant_os_common.pipeline import TradingPipeline

    p = TradingPipeline()
    snap = TokenSnapshot(
        instrument_id="sol:MOON",
        symbol="MOON",
        pool=PoolSnapshot(
            instrument_id="sol:MOON",
            liquidity_usd=300_000,
            buy_ratio_5m=0.72,
            volume_z_5m=2.0,
            spread_bps=50,
            price=0.005,
            ts=time.time(),
        ),
        smart_money_net_usd_15m=40_000,
        holder_growth_1h_pct=8,
        safety=SafetyReport(instrument_id="sol:MOON", pass_safety=True, ts=time.time()),
        ts=time.time(),
    )
    prs, timing, _ = p.run(snap)
    assert prs.instrument_id == "sol:MOON"
    assert timing.instrument_id == "sol:MOON"
