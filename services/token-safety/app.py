"""Token safety scanner — port 8003 (rules + mock)."""

import time

from fastapi import FastAPI

from quant_os_common.models import SafetyReport, TokenSnapshot

app = FastAPI(title="token-safety", version="0.1.0")


def scan(snap: TokenSnapshot) -> SafetyReport:
    """Rule-based safety; Phase 4 wires GoPlus/RugCheck."""
    sym = snap.symbol.upper()
    honeypot = "HONEYPOT" in sym or "RUG" in sym
    dev_sold = "DEVSOLD" in sym
    top10 = 90.0 if "WHALE" in sym else 45.0
    lp_locked = 0.0 if "UNLOCK" in sym else 80.0
    sell_tax = 15.0 if "TAX" in sym else 0.0
    rug = 0.9 if honeypot else (0.4 if dev_sold else 0.05)
    ok = not honeypot and sell_tax <= 10 and top10 <= 85 and not dev_sold
    return SafetyReport(
        instrument_id=snap.instrument_id,
        honeypot=honeypot,
        sell_tax_pct=sell_tax,
        top10_holder_pct=top10,
        lp_locked_pct=lp_locked,
        dev_sold=dev_sold,
        rug_score=rug,
        pass_safety=ok,
        ts=time.time(),
    )


@app.get("/health")
def health():
    return {"status": "ok", "service": "token-safety"}


@app.post("/scan", response_model=SafetyReport)
def scan_endpoint(snap: TokenSnapshot):
    return scan(snap)
