# Memecoin & crypto — Pump Readiness Engine (PRE)

[← Full architecture](ARCHITECTURE.md) · [Finance canon](finance-canon.md) · [Timing engine](timing-engine.md)

## Purpose

Detect coins **entering pump-prone conditions** before the crowd — with on-chain proof, social velocity, and microstructure — then hand off to the **timing engine** for exact buy/sell windows. Built for Solana/Base/ETH memes and liquid alts; same framework scales to new launchpads.

---

## Pump Readiness Score (PRS)

Single **0–100** score per `instrument_id`, refreshed every 1–5 s (configurable).

| Band | Label | Action |
|------|-------|--------|
| 0–39 | Cold | Watchlist only |
| 40–69 | Warming | Shadow alerts; no auto size |
| 70–84 | Hot | Human or algo **arm**; timing meta-label required |
| 85–94 | Ignition | Auto size allowed if risk + rug pass |
| 95–100 | Blow-off risk | **Reduce** or exit; reflexivity monitor override |

PRS is a **weighted ensemble** of sub-scores (all calibrated to probabilities in production).

```mermaid
flowchart LR
    subgraph OnChain["On-chain (35%)"]
        H[Holder velocity]
        W[Whale accumulation]
        L[LP safety score]
    end
    subgraph Social["Social (25%)"]
        X[X/Telegram velocity]
        N[Narrative match]
    end
    subgraph Micro["Microstructure (30%)"]
        V[Volume burst]
        I[Buy imbalance]
        VP[VPIN proxy]
    end
    subgraph Phase["Wyckoff phase (10%)"]
        P[Accumulation score]
    end
    OnChain --> PRS[Pump Readiness Score]
    Social --> PRS
    Micro --> PRS
    Phase --> PRS
    G[Graham rug gate] -.->|fail = PRS 0| PRS
```

---

## Sub-score definitions

### 1. On-chain intelligence (`chain-scanner`)

| Feature | Pump signal | Source |
|---------|-------------|--------|
| **New holder velocity** | Unique wallets / hour ↑ 3σ vs 7d | RPC indexers, Helius, Alchemy |
| **Whale accumulation** | Top 10 wallets net buy, excluding CEX hot wallets | Labeled wallet graph |
| **LP safety** | Lock duration, renounced mint, single-sided drain risk | RugCheck, GoPlus, internal bytecode rules |
| **Sniper concentration** | % supply in wallets &lt; 5 min old | Launch sniper detection |
| **Dev wallet drift** | Dev sells &gt; X% → instant PRS collapse | Wallet tags |

**Graham gate (hard):** LP lock &lt; threshold OR honeypot OR mint authority + sell tax → **PRS = 0**, audit event `RUG_BLOCK`.

### 2. Social & narrative (`social-alpha`)

| Feature | Pump signal |
|---------|-------------|
| Mention velocity | X/Telegram/Discord posts per minute vs baseline |
| Unique author growth | Not just bot reposts (entropy filter) |
| Influencer tier weight | Credibility-weighted mention score |
| **Narrative cluster** | Embedding distance to **today’s trending themes** (AI agents, political, animal meta) |

**Kahneman crowding penalty:** If mentions ↑ 10× but unique wallets ↑ &lt; 2×, multiply social sub-score by 0.5 (late crowd).

### 3. Market microstructure (`meme-micro`)

| Feature | Pump signal |
|---------|-------------|
| Volume burst | 5m volume / 24h avg volume |
| Buy/sell imbalance | Aggressive buy % on DEX trades |
| Spread tightening | Effective spread narrowing with rising vol (O’Hara) |
| **VPIN proxy** | Bucketed volume imbalance → informed flow alert |
| CEX catalyst | Listing detection, perp OI spike |

### 4. Wyckoff phase (`phase-detector`)

| Phase | Behavior |
|-------|----------|
| **Accumulation** | Range-bound, declining vol, PRS builds quietly |
| **Markup** | PRS 70–90, Livermore trend confirms |
| **Distribution** | High PRS but reflexivity negative → exit only |

---

## Advanced alpha stack (Layer 2 extension)

New services (see [COMPONENTS.md](COMPONENTS.md)):

| Service | Role |
|---------|------|
| `chain-scanner` | On-chain features, rug screen |
| `social-alpha` | NLP + velocity |
| `pump-readiness` | PRS ensemble + calibration |
| `phase-detector` | Wyckoff / VSA state machine |
| `reflexivity-monitor` | Soros-style divergence |
| `timing-engine` | Meta-label buy/sell windows |

### ML architecture (high precision, not magic 99%)

| Stage | Model | Output |
|-------|-------|--------|
| **Universe filter** | Rules + XGBoost | tradable yes/no |
| **PRS ensemble** | XGBoost + LightGBM + small LSTM on seq features | `p_pump_6h`, `p_pump_24h` |
| **Meta-label timing** | Binary classifier (López de Prado) | `p_enter_now`, `p_exit_now` |
| **Calibration** | Isotonic / Platt on holdout | Reliable probabilities for UI |

**Training discipline (mandatory):**

- Purged k-fold with embargo (no leakage across pump events)
- Separate **train / validation / shadow / live** coin cohorts by birth date
- Label: forward return &gt; +X% within Y hours **and** max drawdown &lt; Z% (define in `labels/pump_v1.yaml`)
- Report **precision@K, recall, Brier, calibration curve** — never raw “accuracy” on imbalanced data

### Signal combiner (meme mode)

When `asset_class = MEME`:

1. Override equity weights; use **PRS × meta_timing × Kelly fraction**
2. IC-weighting from rolling **realized pump capture** (did we enter before 50% of move?)
3. Regime switch: `risk_on_meme` vs `dead_zone` (low global DEX vol)

Kafka topic: `pump.signals.v1` → `targets.v1` with fields:

```text
instrument_id, prs, p_pump_6h, phase, rug_pass, enter_signal, exit_signal, size_hint
```

---

## Dashboard (trader UX)

| Panel | Shows |
|-------|--------|
| **Ignition board** | Top 50 PRS, rug badge, phase, time since launch |
| **Why pumping** | SHAP-style top 3 features (liquidity, social, whales) |
| **Timing ribbon** | Green = meta enter; red = exit; yellow = wait |
| **Rug radar** | Failed Graham checks in last hour |

---

## Risk overlays (meme-specific)

| Rule | Source |
|------|--------|
| Max position 2% NAV per meme | Schwager / firm policy |
| Quarter-Kelly cap | Thorp |
| Auto exit if LP unlock &lt; 24h | Graham |
| Kill if portfolio CVaR breach | Taleb |
| No averaging down on PRS drop &gt; 30 pts | Playbook |

---

## Feedback loop

- Layer 6 tracks **pump capture ratio** (entry to peak / total move)
- False ignitions → down-weight social sub-model
- Rug false negatives → retrain `rug-screen` with priority weighting

**Next:** [Timing engine — right-time buy/sell](timing-engine.md)
