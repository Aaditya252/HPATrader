# Build progress — ALL PHASES COMPLETE

**Resume:** `.\scripts\run_dev.ps1` → http://127.0.0.1:8080/

---

## Phase checklist

| Phase | Description             | Status |
| ----- | ----------------------- | ------ |
| 0     | Architecture docs       | ✅     |
| 1     | Monorepo + pipeline     | ✅     |
| 2     | Redis + SSE             | ✅     |
| 3     | Kafka/Redpanda          | ✅     |
| 4     | DexScreener live data   | ✅     |
| 5     | ML calibration + Tier-1 | ✅     |
| 6     | Pre-trade + paper DEX   | ✅     |
| 7     | React Pump Radar UI     | ✅     |
| 8     | Real Wallet (Pump.fun)  | ✅     |

---

## Full stack services

| Port  | Service                       |
| ----- | ----------------------------- |
| 8080  | api-gateway + React UI        |
| 8001  | pump-readiness                |
| 8002  | timing-engine                 |
| 8003  | token-safety                  |
| 8004  | mock-feed                     |
| 8005  | pre-trade (Kelly, daily loss) |
| 8006  | chain-ingest-dexscreener      |
| 8007  | ml-inference                  |
| 8008  | dex-executor (paper)          |
| 6379  | Redis                         |
| 19092 | Kafka                         |

---

## Phase 5 — ML

- `libs/quant_os_common/ml_scorer.py` — logistic + Platt calibration
- `models/pump_model.json` — feature weights
- Pipeline sets `p_pump_calibrated` before Tier-1 gate

## Phase 6 — Paper execution

- `paper_portfolio.py` — positions, fills, PnL
- `execution.py` — auto buy/sell on timing signals
- `pre-trade` — fractional Kelly, meme book %, daily loss limit
- `AUTO_TRADE_ENABLED=true` in run_dev

## Phase 7 — React UI

- `ui/pump-radar-app/` — Vite + React
- Build: `.\scripts\build_ui.ps1`
- Served at http://127.0.0.1:8080/ (after build)
- Dev: `cd ui/pump-radar-app && npm run dev` → :5173

---

## Quick commands

```powershell
.\scripts\run_dev.ps1
.\scripts\build_ui.ps1
GET  http://127.0.0.1:8080/health
GET  http://127.0.0.1:8080/portfolio
POST http://127.0.0.1:8080/feed/start?source=dexscreener
```

---

## Env

```
USE_REDIS=true
USE_KAFKA=true
FEED_MODE=dexscreener
AUTO_TRADE_ENABLED=true
PAPER_STARTING_USD=10000
```

## Phase 8 — Real Wallet (Pump.fun)

- `solana_executor.py` — Solana blockchain integration
- `execution.py` — routes to real or paper executor
- `WALLET_SETUP.md` — full setup guide
- `REAL_WALLET_QUICKSTART.md` — quick reference

### To enable real wallet trading:

1. Set in `.env`:

```env
USE_REAL_WALLET=true
WALLET_PRIVATE_KEY=your_private_key_or_path
DRY_RUN=true
MAX_PER_TRADE_SOL=0.05
```

2. Install Solana SDK:

```powershell
pip install -e ".[dev]" -U
```

3. Test with `DRY_RUN=true` first (logs trades, no execution)

4. When ready, set `DRY_RUN=false` for real trades

### Real wallet features:

- Jupiter API integration for best swap routes
- Configurable slippage & max per-trade SOL
- Private RPC support (Alchemy, Helius)
- Dry-run mode for testing
- Real-time balance checking
- Full trade logging with Solscan links
