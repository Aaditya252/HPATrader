"""Paper trading portfolio — Phase 6."""

from __future__ import annotations

import time
import uuid

from pydantic import BaseModel, Field

from quant_os_common.config import settings
from quant_os_common.store import store


class Position(BaseModel):
    instrument_id: str
    symbol: str
    qty: float
    avg_price: float
    opened_ts: float


class Fill(BaseModel):
    fill_id: str
    instrument_id: str
    side: str
    qty: float
    price: float
    notional_usd: float
    ts: float
    reason: str = ""


class PortfolioState(BaseModel):
    cash_usd: float
    positions: list[Position] = Field(default_factory=list)
    fills: list[Fill] = Field(default_factory=list)
    realized_pnl_usd: float = 0.0


NS = "paper"


def _load() -> PortfolioState:
    raw = store.get(NS, "main", PortfolioState)
    if raw:
        return raw
    return PortfolioState(cash_usd=settings.paper_starting_usd)


def _save(state: PortfolioState) -> None:
    store.set(NS, "main", state, publish=True)


def get_portfolio() -> PortfolioState:
    return _load()


def mark_value(state: PortfolioState, prices: dict[str, float]) -> float:
    total = state.cash_usd
    for pos in state.positions:
        px = prices.get(pos.instrument_id, pos.avg_price)
        total += pos.qty * px
    return total


def buy(
    instrument_id: str,
    symbol: str,
    notional_usd: float,
    price: float,
    reason: str = "enter_long",
) -> Fill | None:
    if price <= 0 or notional_usd <= 0:
        return None
    state = _load()
    if notional_usd > state.cash_usd:
        notional_usd = state.cash_usd
    qty = notional_usd / price
    state.cash_usd -= notional_usd
    for pos in state.positions:
        if pos.instrument_id == instrument_id:
            new_qty = pos.qty + qty
            pos.avg_price = (pos.avg_price * pos.qty + price * qty) / new_qty
            pos.qty = new_qty
            break
    else:
        state.positions.append(
            Position(
                instrument_id=instrument_id,
                symbol=symbol,
                qty=qty,
                avg_price=price,
                opened_ts=time.time(),
            )
        )
    fill = Fill(
        fill_id=str(uuid.uuid4())[:8],
        instrument_id=instrument_id,
        side="buy",
        qty=qty,
        price=price,
        notional_usd=notional_usd,
        ts=time.time(),
        reason=reason,
    )
    state.fills.append(fill)
    _save(state)
    return fill


def sell(
    instrument_id: str,
    price: float,
    fraction: float = 1.0,
    reason: str = "exit",
) -> Fill | None:
    state = _load()
    pos = next((p for p in state.positions if p.instrument_id == instrument_id), None)
    if not pos or price <= 0:
        return None
    qty = pos.qty * max(0.0, min(1.0, fraction))
    notional = qty * price
    pnl = qty * (price - pos.avg_price)
    state.cash_usd += notional
    state.realized_pnl_usd += pnl
    pos.qty -= qty
    if pos.qty < 1e-12:
        state.positions = [p for p in state.positions if p.instrument_id != instrument_id]
    fill = Fill(
        fill_id=str(uuid.uuid4())[:8],
        instrument_id=instrument_id,
        side="sell",
        qty=qty,
        price=price,
        notional_usd=notional,
        ts=time.time(),
        reason=reason,
    )
    state.fills.append(fill)
    _save(state)
    return fill
