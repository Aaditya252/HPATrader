"""Feature vector for pump ML model."""

from __future__ import annotations

import math

from quant_os_common.models import TokenSnapshot


def extract_features(snap: TokenSnapshot, prev_prs: float | None = None) -> list[float]:
    p = snap.pool
    prs_slope = (0.0 if prev_prs is None else max(-20, min(20, 0)))  # filled by caller
    social = snap.social
    return [
        0.0,  # prs_norm placeholder
        max(0.0, min(1.0, p.buy_ratio_5m)),
        max(-3.0, min(5.0, p.volume_z_5m)) / 5.0,
        math.log10(max(p.liquidity_usd, 100)) / 6.0,
        min(1.0, snap.holder_growth_1h_pct / 30.0),
        max(-1.0, min(1.0, snap.smart_money_net_usd_15m / 100_000)),
        min(1.0, (social.mention_slope_5m / 10.0) if social else 0.0),
        (social.influencer_score if social else 0.0),
        max(0.0, min(1.0, p.spread_bps / 200.0)),
        0.0,  # prs_slope placeholder
    ]


def extract_with_prs(snap: TokenSnapshot, prs: float, prev_prs: float | None) -> list[float]:
    f = extract_features(snap, prev_prs)
    f[0] = prs / 100.0
    f[9] = 0.0 if prev_prs is None else max(-1.0, min(1.0, (prs - prev_prs) / 20.0))
    return f
