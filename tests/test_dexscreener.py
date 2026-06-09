import time

from quant_os_common.dexscreener_client import _pick_best_pair, pair_to_snapshot


SAMPLE_PAIR = {
    "chainId": "solana",
    "dexId": "raydium",
    "pairAddress": "ABC123pair",
    "baseToken": {
        "address": "So11111111111111111111111111111111111111112",
        "name": "Wrapped SOL",
        "symbol": "WSOL",
    },
    "quoteToken": {"address": "USDC", "symbol": "USDC"},
    "priceUsd": "0.0042",
    "liquidity": {"usd": 125000},
    "volume": {"m5": 45000, "h1": 200000},
    "priceChange": {"m5": 12.5, "h1": 35.0},
    "txns": {"m5": {"buys": 120, "sells": 45}},
}


def test_pair_to_snapshot():
    snap = pair_to_snapshot(SAMPLE_PAIR, boost_score=0.6)
    assert snap is not None
    assert snap.instrument_id.startswith("sol:")
    assert snap.symbol == "WSOL"
    assert snap.pool.liquidity_usd == 125000
    assert snap.pool.price == 0.0042
    assert snap.pool.buy_ratio_5m > 0.7
    assert snap.social is not None
    assert snap.social.influencer_score == 0.6


def test_pick_best_pair_by_liquidity():
    low = {**SAMPLE_PAIR, "liquidity": {"usd": 1000}}
    high = {**SAMPLE_PAIR, "liquidity": {"usd": 500000}}
    best = _pick_best_pair([low, high], "solana")
    assert best is not None
    assert best["liquidity"]["usd"] == 500000


def test_volume_z_increases_on_spike():
    iid = "sol:testvol"
    p1 = {**SAMPLE_PAIR, "baseToken": {**SAMPLE_PAIR["baseToken"], "address": "testvol"}, "volume": {"m5": 1000}}
    p2 = {**p1, "volume": {"m5": 50000}}
    s1 = pair_to_snapshot(p1)
    s2 = pair_to_snapshot(p2)
    assert s1 is not None and s2 is not None
    assert s2.pool.volume_z_5m >= s1.pool.volume_z_5m or s2.pool.volume_z_5m > 1.0
