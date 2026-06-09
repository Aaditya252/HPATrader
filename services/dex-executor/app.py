"""Paper DEX executor — port 8008."""

from fastapi import FastAPI
from pydantic import BaseModel

from quant_os_common.config import settings
from quant_os_common.execution import portfolio_summary
from quant_os_common.models import PRSResult, TimingState, TokenSnapshot
from quant_os_common.paper_portfolio import buy, get_portfolio, sell
from quant_os_common.store import store

app = FastAPI(title="dex-executor", version="0.1.0")


class SwapRequest(BaseModel):
    snapshot: TokenSnapshot
    prs: PRSResult
    timing: TimingState
    notional_usd: float = 1000.0


@app.get("/health")
def health():
    prices = {}
    for iid in store.keys("snapshots"):
        s = store.get("snapshots", iid, TokenSnapshot)
        if s:
            prices[iid] = s.pool.price
    return {
        "status": "ok",
        "service": "dex-executor",
        "mode": "paper",
        "auto_trade": settings.auto_trade_enabled,
        **portfolio_summary(prices),
    }


@app.get("/portfolio")
def portfolio():
    prices = {}
    for iid in store.keys("snapshots"):
        s = store.get("snapshots", iid, TokenSnapshot)
        if s:
            prices[iid] = s.pool.price
    p = get_portfolio()
    return {
        **portfolio_summary(prices),
        "positions": [x.model_dump() for x in p.positions],
        "recent_fills": [x.model_dump() for x in p.fills[-20:]],
    }


@app.post("/swap")
def swap(req: SwapRequest):
    snap, prs, timing = req.snapshot, req.prs, req.timing
    px = snap.pool.price
    if timing.exit_all:
        f = sell(snap.instrument_id, px, 1.0, "exit_all")
        return {"side": "sell", "fill": f.model_dump() if f else None}
    if timing.exit_partial:
        f = sell(snap.instrument_id, px, 0.33, "exit_partial")
        return {"side": "sell", "fill": f.model_dump() if f else None}
    if timing.enter_long:
        f = buy(snap.instrument_id, snap.symbol, req.notional_usd, px, "enter_long")
        return {"side": "buy", "fill": f.model_dump() if f else None}
    return {"side": "none"}


@app.post("/reset")
def reset_portfolio():
    from quant_os_common.paper_portfolio import PortfolioState

    state = PortfolioState(cash_usd=settings.paper_starting_usd)
    store.set("paper", "main", state, publish=False)
    return {"status": "reset", "cash_usd": state.cash_usd}
