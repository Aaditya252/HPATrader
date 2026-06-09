import time

from quant_os_common.models import PoolSnapshot, TokenSnapshot
from quant_os_common.paper_portfolio import buy, get_portfolio, sell
from quant_os_common.store import store


def setup_memory_store():
    from quant_os_common.store import MemoryStore

    store._impl = MemoryStore()
    store._mode = "memory"


def test_paper_buy_sell():
    setup_memory_store()
    snap = TokenSnapshot(
        instrument_id="sol:PAPER",
        symbol="PAPER",
        pool=PoolSnapshot(
            instrument_id="sol:PAPER",
            liquidity_usd=50_000,
            price=1.0,
            ts=time.time(),
        ),
        ts=time.time(),
    )
    f1 = buy(snap.instrument_id, snap.symbol, 1000, 1.0)
    assert f1 is not None
    p = get_portfolio()
    assert len(p.positions) == 1
    f2 = sell(snap.instrument_id, 1.2, 1.0)
    assert f2 is not None
    assert get_portfolio().cash_usd > 9000
