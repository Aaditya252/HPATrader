"""Pre-trade risk gates — Thorp Kelly + meme book limits."""

from fastapi import FastAPI
from pydantic import BaseModel

from quant_os_common.config import settings
from quant_os_common.execution import portfolio_summary
from quant_os_common.models import PRSResult, TimingState, TokenSnapshot
from quant_os_common.paper_portfolio import get_portfolio
from quant_os_common.store import store

app = FastAPI(title="pre-trade", version="0.1.0")


class PreTradeRequest(BaseModel):
    prs: PRSResult
    timing: TimingState
    notional_usd: float = 1000.0


class PreTradeResponse(BaseModel):
    pass_: bool
    reason: str = ""
    clipped_notional_usd: float = 0.0
    kelly_fraction: float = 0.0


def _prices() -> dict[str, float]:
    prices = {}
    for iid in store.keys("snapshots"):
        s = store.get("snapshots", iid, TokenSnapshot)
        if s:
            prices[iid] = s.pool.price
    return prices


def _daily_loss_breached() -> bool:
    p = get_portfolio()
    summary = portfolio_summary(_prices())
    start = settings.paper_starting_usd
    equity = summary["equity_usd"]
    dd = (start - equity) / start if start else 0
    return dd >= settings.daily_loss_limit_pct


@app.get("/health")
def health():
    return {"status": "ok", "service": "pre-trade", **portfolio_summary(_prices())}


@app.post("/check", response_model=PreTradeResponse)
def check(req: PreTradeRequest):
    p, t = req.prs, req.timing
    if _daily_loss_breached():
        return PreTradeResponse(pass_=False, reason="daily_loss_limit")
    if not p.safety_pass:
        return PreTradeResponse(pass_=False, reason="safety_veto")
    if p.tier == "T0":
        return PreTradeResponse(pass_=False, reason="tier0_watch_only")
    if t.exit_all:
        return PreTradeResponse(pass_=False, reason="exit_signal_active")
    if p.tier == "T1" and not t.enter_long:
        return PreTradeResponse(pass_=False, reason="tier1_requires_timing_enter")
    if p.tier == "T1" and p.p_pump < settings.tier1_pump_threshold:
        return PreTradeResponse(pass_=False, reason="below_tier1_pump_threshold")

    # Fractional Kelly from edge proxy (Thorp)
    edge = max(0.0, p.p_pump - 0.5)
    kelly = min(0.25, edge * 0.5)
    summary = portfolio_summary(_prices())
    max_notional = summary["equity_usd"] * kelly
    cap_tier = 5000.0 if p.tier == "T2" else 15000.0
    max_notional = min(max_notional, cap_tier)
    max_notional = min(max_notional, summary["equity_usd"] * settings.meme_book_max_pct)

    clipped = min(req.notional_usd, max_notional)
    if clipped < 50:
        return PreTradeResponse(pass_=False, reason="notional_too_small", kelly_fraction=kelly)
    return PreTradeResponse(
        pass_=True,
        reason="ok",
        clipped_notional_usd=round(clipped, 2),
        kelly_fraction=round(kelly, 4),
    )
