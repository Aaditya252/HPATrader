# Memecoin & crypto pump-readiness engine

[← Layer 2 overview](layer-02-alpha-engine.md) · [Finance canon](FINANCE_CANON.md) · [Timing engine](layer-02-timing-engine.md)

## Purpose

Detect coins **entering pre-pump accumulation** before social explosion, with enough safety checks to avoid rugs — then hand off to the **timing engine** for exact buy/sell moments.

**Markets:** Solana, Base, Ethereum memecoins; primary venues via DEX (Raydium, Pump.fun, Uniswap v2/v3, Jupiter aggregation).

---

## Pump Readiness Score (PRS)

Composite score `0..1` updated every **1–5 s** per token (sub-second on whale alerts).

```mermaid
flowchart LR
    subgraph OnChain["On-chain (40%)"]
        W[Smart wallet flow]
        H[Holder velocity]
        L[Liquidity depth + lock]
    end
    subgraph Micro["DEX microstructure (25%)"]
        V[Volume anomaly]
        I[Impact / spread tightening]
        B[Buy pressure imbalance]
    end
    subgraph Social["Social velocity (25%)"]
        T[Twitter/X acceleration]
        TG[Telegram member slope]
        INF[Influencer tier weight]
    end
    subgraph Safety["Safety (10%, veto)"]
        RUG[Rug / honeypot scan]
        DEV[Dev wallet sell flag]
    end
    OnChain --> PRS[Pump Readiness Score]
    Micro --> PRS
    Social --> PRS
    Safety -->|fail = 0| PRS
```

### Feature catalog

| Feature | Signal | Source |
|---------|--------|--------|
| **Smart money inflow** | Known profitable wallets net buy 15m | Geyser / indexer |
| **Holder acceleration** | Unique holders +% in 1h | On-chain |
| **LP quality** | Locked %, renounced mint, pool age | RugCheck, GoPlus |
| **Volume Z-score** | vs 7d baseline | DEX OHLCV |
| **Bid/ask recovery** | Spread narrows after dip | Pool snapshots |
| **Buy/sell ratio** | Taker buy % &gt; 65% sustained | Trade stream |
| **Social derivative** | d/dt mentions, not level | X API, TG scrapers |
| **Narrative match** | Embedding sim to hot themes (AI, political, animal) | LLM batch |
| **Bundler / sniper risk** | High % supply in 1 block | Mempool / block analysis |

### Pump phases (state machine)

| Phase | PRS range | Behavior |
|-------|-----------|----------|
| `DORMANT` | &lt; 0.35 | Watchlist only |
| `ACCUMULATION` | 0.35 – 0.65 | Smart money building; **no chase** |
| `PRE_PUMP` | 0.65 – 0.85 | Tier-2 size allowed; tighten stops |
| `IGNITION` | &gt; 0.85 | Timing engine arms entries |
| `BLOW_OFF` | vol climax + social peak | **Exit bias** — Livermore distribution |
| `DECAY` | PRS slope &lt; 0 | Flatten; drift detector logs IC |

---

## Advanced alpha stack (memecoin mode)

### 1. Ensemble models (Layer 2 `ml-inference`)

| Model | Input | Output |
|-------|--------|--------|
| **XGBoost** | Tabular on-chain + volume | P(pump 2h) |
| **LSTM** | Sequence of trades + social | P(pump 2h) |
| **Graph neural net** | Wallet transfer graph | P(rug), P(coordinated pump) |
| **LLM classifier** | Name, narrative, TG bio | Theme cluster + scam lexicon |

All export **calibrated** probabilities (Platt / isotonic on rolling holdout).

### 2. Tier-1 conviction gate (“0.99”)

Trade **only** when **all** pass:

```text
P_pump_calibrated ≥ 0.99
PRS ≥ 0.85
rug_score ≤ 0.05
liquidity_usd ≥ min_liquidity
timing_engine.state == ENTER_LONG
risk.pre_trade == PASS
```

Expected frequency: **handful of signals per day** across universe — precision over volume (Schwager discipline).

### 3. Anti-patterns (hard reject)

- Honeypot / sell tax &gt; 10%  
- Top 10 wallets &gt; 80% supply (configurable)  
- Dev sold &gt; X% in launch window  
- Liquidity not locked &lt; 30 days  
- Copycat ticker on known scam deployer list  

---

## Data dependencies (Layer 1 extensions)

See [layer-01-market-data.md](layer-01-market-data.md#crypto--memecoin-feeds).

Kafka topics:

- `chain.trades.v1` — DEX swaps normalized  
- `chain.pool.v1` — Reserves, price, LP events  
- `social.velocity.v1` — Per-token mention slopes  
- `pump.prs.v1` — PRS + phase + model outputs  

---

## Outputs to execution

| Event | Consumer |
|-------|----------|
| `PumpCandidate` | UI radar, alerts |
| `EnterSignal` | Timing engine → risk → DEX sniper |
| `ExitSignal` | Scale-out, trailing stop, kill remainder |

**DEX execution path:** Jupiter / Jito bundles (Solana), private RPC, slippage caps, MEV-protection flag.

---

## Backtest & validation (Layer 6)

- Label: forward return &gt; +50% (config) within 2h without −30% drawdown first  
- Report: precision@5, precision@20, Brier, calibration curve  
- **Walk-forward only** — memecoin regime shifts weekly  

---

## UI: Pump Radar (Layer 5)

- Heatmap by PRS, phase badges  
- Click-through: wallet graph, social sparkline, safety checklist  
- One-click **arm** / **disarm** auto-trader per tier  
