import time

from quant_os_common.ml_scorer import PumpModel
from quant_os_common.models import PoolSnapshot, TokenSnapshot


def test_ml_calibrated_high_momentum():
    model = PumpModel()
    snap = TokenSnapshot(
        instrument_id="sol:ML",
        symbol="ML",
        pool=PoolSnapshot(
            instrument_id="sol:ML",
            liquidity_usd=200_000,
            price=0.01,
            buy_ratio_5m=0.78,
            volume_z_5m=2.5,
            spread_bps=40,
            ts=time.time(),
        ),
        smart_money_net_usd_15m=50_000,
        holder_growth_1h_pct=10,
        ts=time.time(),
    )
    pred = model.predict(snap, prs=82.0, prev_prs=70.0)
    assert 0 < pred["p_pump_calibrated"] <= 1
    assert pred["p_pump_calibrated"] >= pred["p_pump_raw"] * 0.5


def test_pipeline_uses_ml_tier():
    from quant_os_common.pipeline import TradingPipeline
    from quant_os_common.models import SafetyReport

    p = TradingPipeline()
    snap = TokenSnapshot(
        instrument_id="sol:TIER",
        symbol="TIER",
        pool=PoolSnapshot(
            instrument_id="sol:TIER",
            liquidity_usd=300_000,
            price=0.02,
            buy_ratio_5m=0.72,
            volume_z_5m=2.0,
            spread_bps=50,
            ts=time.time(),
        ),
        smart_money_net_usd_15m=40_000,
        holder_growth_1h_pct=8,
        safety=SafetyReport(instrument_id="sol:TIER", pass_safety=True, ts=time.time()),
        ts=time.time(),
    )
    prs, timing, _ = p.run(snap)
    assert prs.p_pump > 0
