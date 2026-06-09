"""DexScreener API client → TokenSnapshot."""

from __future__ import annotations

import logging
import time
from typing import Any

import httpx

from quant_os_common.config import settings
from quant_os_common.models import PoolSnapshot, SocialVelocity, TokenSnapshot
from quant_os_common.volume_tracker import VolumeTracker

logger = logging.getLogger(__name__)

_tracker = VolumeTracker()


_CHAIN_SHORT = {"solana": "sol", "ethereum": "eth", "base": "base", "bsc": "bsc"}


def instrument_id(chain: str, token_address: str) -> str:
    short = _CHAIN_SHORT.get(chain, chain.split(":")[0] if ":" in chain else chain)
    return f"{short}:{token_address}"


def _f(val: Any, default: float = 0.0) -> float:
    try:
        return float(val)
    except (TypeError, ValueError):
        return default


def _pick_best_pair(pairs: list[dict], chain: str) -> dict | None:
    sol_pairs = [p for p in pairs if p.get("chainId") == chain]
    if not sol_pairs:
        sol_pairs = pairs
    if not sol_pairs:
        return None
    return max(sol_pairs, key=lambda p: _f((p.get("liquidity") or {}).get("usd")))


def pair_to_snapshot(pair: dict, boost_score: float = 0.0) -> TokenSnapshot | None:
    chain = pair.get("chainId", settings.dexscreener_chain)
    base = pair.get("baseToken") or {}
    addr = base.get("address")
    if not addr:
        return None

    iid = instrument_id(chain, addr)
    symbol = (base.get("symbol") or base.get("name") or addr[:8]).upper()
    liq = _f((pair.get("liquidity") or {}).get("usd"))
    price = _f(pair.get("priceUsd"))
    vol = pair.get("volume") or {}
    vol_m5 = _f(vol.get("m5"))
    txns = (pair.get("txns") or {}).get("m5") or {}
    buys = int(txns.get("buys") or 0)
    sells = int(txns.get("sells") or 0)
    total_txn = buys + sells
    buy_ratio = buys / total_txn if total_txn else 0.5

    pc = pair.get("priceChange") or {}
    chg_m5 = _f(pc.get("m5"))
    spread_bps = min(300.0, max(15.0, abs(chg_m5) * 8 + 30))

    vol_z = _tracker.z_score(iid, vol_m5)
    # Proxy "social" from DexScreener boost + short-term momentum
    mention_slope = max(0.0, chg_m5 / 10.0) + boost_score * 0.5
    holder_proxy = max(0.0, _f(pc.get("h1")) / 5.0)

    now = time.time()
    return TokenSnapshot(
        instrument_id=iid,
        symbol=symbol,
        pool=PoolSnapshot(
            instrument_id=iid,
            liquidity_usd=liq,
            price=price,
            buy_ratio_5m=buy_ratio,
            volume_z_5m=vol_z,
            spread_bps=spread_bps,
            ts=now,
        ),
        social=SocialVelocity(
            instrument_id=iid,
            mention_slope_5m=mention_slope,
            mention_slope_1h=mention_slope * 0.4,
            influencer_score=min(1.0, boost_score),
            ts=now,
        ),
        smart_money_net_usd_15m=vol_m5 * (buy_ratio - 0.5) * 2,
        holder_growth_1h_pct=holder_proxy,
        ts=now,
    )


class DexScreenerClient:
    def __init__(
        self,
        base_url: str | None = None,
        chain: str | None = None,
    ) -> None:
        self.base_url = (base_url or settings.dexscreener_base_url).rstrip("/")
        self.chain = chain or settings.dexscreener_chain

    async def fetch_boosted_tokens(self, client: httpx.AsyncClient) -> list[str]:
        """Return token addresses from latest boosts (Solana)."""
        addresses: list[str] = []
        for path in ("/token-boosts/latest/v1", "/token-boosts/top/v1"):
            try:
                r = await client.get(f"{self.base_url}{path}")
                if r.status_code != 200:
                    continue
                data = r.json()
                items = data if isinstance(data, list) else data.get("boosts") or []
                for item in items:
                    if not isinstance(item, dict):
                        continue
                    chain = item.get("chainId") or item.get("chain")
                    if chain and chain != self.chain:
                        continue
                    addr = item.get("tokenAddress") or item.get("token_address")
                    if addr and addr not in addresses:
                        addresses.append(addr)
            except Exception as e:
                logger.warning("boost fetch %s failed: %s", path, e)
        return addresses[: settings.dexscreener_max_tokens]

    async def fetch_token_snapshots(
        self,
        token_addresses: list[str],
        boost_map: dict[str, float] | None = None,
    ) -> list[TokenSnapshot]:
        if not token_addresses:
            return []
        boost_map = boost_map or {}
        snapshots: list[TokenSnapshot] = []
        async with httpx.AsyncClient(timeout=15.0) as client:
            # API allows up to 30 addresses comma-separated
            chunk_size = 30
            for i in range(0, len(token_addresses), chunk_size):
                chunk = token_addresses[i : i + chunk_size]
                joined = ",".join(chunk)
                url = f"{self.base_url}/latest/dex/tokens/{joined}"
                try:
                    r = await client.get(url)
                    if r.status_code != 200:
                        logger.warning("tokens fetch %s: %s", r.status_code, r.text[:200])
                        continue
                    body = r.json()
                    pairs = body.get("pairs") if isinstance(body, dict) else None
                    if not pairs:
                        continue
                    by_token: dict[str, list[dict]] = {}
                    for p in pairs:
                        base = (p.get("baseToken") or {}).get("address")
                        if base:
                            by_token.setdefault(base, []).append(p)
                    for addr in chunk:
                        best = _pick_best_pair(by_token.get(addr, []), self.chain)
                        if not best:
                            continue
                        snap = pair_to_snapshot(best, boost_map.get(addr, 0.0))
                        if snap and snap.pool.liquidity_usd > 0:
                            snapshots.append(snap)
                except Exception as e:
                    logger.warning("tokens chunk failed: %s", e)
        return snapshots

    async def discover_and_fetch(self) -> list[TokenSnapshot]:
        async with httpx.AsyncClient(timeout=15.0) as client:
            addrs = await self.fetch_boosted_tokens(client)
        if not addrs:
            logger.info("no boosted tokens; using empty watchlist")
            return []
        boost_map = {a: 0.7 for a in addrs[:5]}
        boost_map.update({a: 0.4 for a in addrs[5:15]})
        return await self.fetch_token_snapshots(addrs, boost_map)
