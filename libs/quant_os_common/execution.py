"""Auto execution orchestrator — Phase 6+7 (paper or real wallet)."""

from __future__ import annotations

import logging

import httpx

from quant_os_common.config import settings
from quant_os_common.models import PRSResult, TimingState, TokenSnapshot
from quant_os_common.paper_portfolio import buy, get_portfolio, sell

logger = logging.getLogger(__name__)


def _get_executor():
    """Load real wallet executor if enabled."""
    if settings.use_real_wallet:
        try:
            from quant_os_common.solana_executor import get_executor
            return get_executor()
        except Exception as e:
            logger.error(f"Failed to initialize Solana executor: {e}")
            return None
    return None


def pre_trade_check_sync(prs: PRSResult, timing: TimingState, notional: float) -> dict:
    with httpx.Client(timeout=3.0) as client:
        r = client.post(
            f"{settings.pre_trade_url}/check",
            json={
                "prs": prs.model_dump(mode="json"),
                "timing": timing.model_dump(mode="json"),
                "notional_usd": notional,
            },
        )
        r.raise_for_status()
        return r.json()


def maybe_execute_paper(
    snap: TokenSnapshot,
    prs: PRSResult,
    timing: TimingState,
) -> dict | None:
    if not settings.auto_trade_enabled:
        return None
    price = snap.pool.price
    if price <= 0:
        return None

    # Route to real wallet executor if enabled
    if settings.use_real_wallet:
        executor = _get_executor()
        if executor:
            return _execute_real_wallet(snap, prs, timing, executor, price)
        else:
            logger.error("Real wallet enabled but executor unavailable")
            return {"action": "error", "error": "Executor init failed"}

    # Default: paper trading
    return _execute_paper(snap, prs, timing, price)


def _execute_paper(snap: TokenSnapshot, prs: PRSResult, timing: TimingState, price: float) -> dict | None:
    """Paper trading execution (simulated)."""
    result: dict = {"action": "none"}

    try:
        if timing.exit_all:
            fill = sell(snap.instrument_id, price, 1.0, "exit_all")
            result = {"action": "sell_all", "fill": fill.model_dump() if fill else None}
        elif timing.exit_partial:
            fill = sell(snap.instrument_id, price, 0.33, "exit_partial")
            result = {"action": "sell_partial", "fill": fill.model_dump() if fill else None}
        elif timing.enter_long and prs.tier in ("T1", "T2"):
            notional = 1000.0 if prs.tier == "T2" else 2000.0
            try:
                check = pre_trade_check_sync(prs, timing, notional)
            except Exception:
                check = {
                    "pass_": prs.safety_pass and prs.tier != "T0",
                    "clipped_notional_usd": notional,
                    "reason": "pre_trade_unreachable",
                }

            if check.get("pass_"):
                usd = float(check.get("clipped_notional_usd", notional))
                fill = buy(snap.instrument_id, snap.symbol, usd, price, "enter_long")
                result = {"action": "buy", "fill": fill.model_dump() if fill else None, "notional": usd}
            else:
                result = {"action": "rejected", "reason": check.get("reason")}
    except Exception as e:
        logger.warning("paper execute failed: %s", e)
        result = {"action": "error", "error": str(e)}

    return result


def _execute_real_wallet(
    snap: TokenSnapshot,
    prs: PRSResult,
    timing: TimingState,
    executor,
    price: float,
) -> dict | None:
    """Real wallet execution on Solana."""
    result: dict = {"action": "none"}

    try:
        if timing.exit_all:
            # Sell all tokens
            result = executor.swap_token_sell(snap.instrument_id, 1e6)  # Placeholder qty
            result["action"] = "sell_all_real"
            logger.info(f"REAL SELL ALL {snap.symbol}")

        elif timing.exit_partial:
            # Partial sell
            result = executor.swap_token_sell(snap.instrument_id, 5e5)  # Placeholder qty
            result["action"] = "sell_partial_real"
            logger.info(f"REAL SELL PARTIAL {snap.symbol}")

        elif timing.enter_long and prs.tier in ("T1", "T2"):
            # Calculate SOL amount from Tier
            sol_amount = settings.max_per_trade_sol
            if prs.tier == "T1":
                sol_amount *= 2  # 2x for Tier-1 confidence

            # Pre-trade checks (same as paper)
            try:
                notional_usd = sol_amount * 40  # Rough SOL→USD at 40
                check = pre_trade_check_sync(prs, timing, notional_usd)
            except Exception:
                check = {"pass_": True, "reason": "pre_trade_offline"}

            if check.get("pass_"):
                result = executor.swap_token_buy(snap.instrument_id, sol_amount)
                result["action"] = "buy_real"
                logger.info(f"REAL BUY {snap.symbol} with {sol_amount} SOL, Tier={prs.tier}")
            else:
                result = {"action": "rejected_real", "reason": check.get("reason")}

    except Exception as e:
        logger.error("real wallet execute failed: %s", e)
        result = {"action": "error_real", "error": str(e)}

    return result


def portfolio_summary(prices: dict[str, float]) -> dict:
    from quant_os_common.paper_portfolio import mark_value

    p = get_portfolio()
    equity = mark_value(p, prices)
    return {
        "cash_usd": round(p.cash_usd, 2),
        "equity_usd": round(equity, 2),
        "realized_pnl_usd": round(p.realized_pnl_usd, 2),
        "positions": len(p.positions),
        "fills": len(p.fills),
    }
