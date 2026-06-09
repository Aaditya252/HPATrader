# Layer 2 — Alpha engine (advanced)

[← Layer 1](layer-01-market-data.md) · [Full architecture](ARCHITECTURE.md) · **Next:** [Layer 3 — Risk](layer-03-risk.md)

**Specialized modules:**

- [Memecoin pump-readiness (PRS)](layer-02-memecoin-pump-alpha.md)  
- [Timing engine — right-time buy/sell](layer-02-timing-engine.md)  
- [Finance canon → code mapping](FINANCE_CANON.md)

## Purpose

Convert market + on-chain + social state into **calibrated, ranked alpha** and **executable targets** — equities quant stack **plus** crypto meme pump detection with institutional-grade calibration (Grinold/Kahn IC, Thorp sizing, Douglas process discipline).

---

## Architecture overview

```mermaid
flowchart TB
    subgraph Inputs
        T[Ticks / DEX trades]
        C[On-chain]
        S[Social velocity]
    end
    subgraph Raw["Signal library"]
        EQ[Equity signals]
        MEM[Memecoin signals]
        TA[TA pack - volume/pivot]
    end
    subgraph Intel["Advanced intel"]
        PRS[Pump readiness score]
        REG[Regime classifier]
        RUG[Rug / scam graph]
    end
    subgraph ML["ML inference - calibrated"]
        XGB[XGBoost]
        LSTM[LSTM]
        GNN[Wallet GNN]
        CAL[Confidence calibrator]
    end
    subgraph Fuse["Fusion"]
        FAC[Factor model]
        COM[IC-weighted combiner]
        T1[Tier-1 gate P >= 0.99]
    end
    subgraph Action["Action"]
        TE[Timing engine]
        OUT[targets.v1 + timing.v1]
    end
    Inputs --> Raw --> Intel --> ML --> CAL --> Fuse
    Fuse --> T1 --> TE --> OUT
    REG --> COM
```

---

## Components

### Signal library (equities + crypto)

| Strategy class | Horizon | Output |
|----------------|---------|--------|
| **Momentum** | 1m – 1d | Directional score, vol-scaled |
| **Mean-reversion** | 1m – 30m | Z-score vs fair value |
| **Stat-arb** | Pairs/baskets | Spread residual |
| **Volatility surface** | Options | Skew/richness |
| **Memecoin breakout** | 1s – 15m | Volume Z, pool imbalance ([PRS doc](layer-02-memecoin-pump-alpha.md)) |
| **Narrative cluster** | 15m – 4h | Theme embedding vs market leaders |
| **Smart-wallet follow** | 1m – 1h | Net flow of labeled wallets |

Each signal: `on_tick` / `on_swap`, rolling **IC**, versioned `strategies/<id>/params.yaml`.

### Pump readiness & meme alpha

Full spec: [layer-02-memecoin-pump-alpha.md](layer-02-memecoin-pump-alpha.md).

- **PRS** — 0..1 pump phase score (accumulation → ignition → blow-off)  
- **Tier-1 gate** — `P_pump ≥ 0.99` + safety + timing (few trades, max precision)  
- **Tier-2** — PRS ≥ 0.65 for smaller probe size  

### Timing engine

Full spec: [layer-02-timing-engine.md](layer-02-timing-engine.md).

- Entry: pivot break, pullback hold, ignition candle, anti-chase  
- Exit: ladder targets, trailing stop, PRS decay, volume climax, rug veto  

### Factor model

- **PCA / Barra-style** — Equities multi-factor  
- **Crypto factors** — Size (mcap), age, liquidity, holder Gini, narrative beta  
- **Feature store** — Point-in-time; `as_of` enforced (no leakage)  

### ML inference (advanced)

| Model | Runtime | Output |
|-------|---------|--------|
| XGBoost | ONNX GPU/CPU | P(pump), P(rug) |
| LSTM | ONNX GPU | Sequence continuation |
| GNN | GPU batch | Wallet coordination score |
| LLM | Batch | Narrative / scam language |
| **Calibrator** | CPU | Isotonic/Platt → **honest probabilities** |

**Confidence calibrator (Kahneman + Douglas):** Shrink raw ML toward base rate; block overconfidence. Publish Brier score live.

### Signal combiner

1. **IC-weighted** (Grinold & Kahn) — weights ∝ IC × √breadth  
2. **Regime switch** (Lo, Murphy) — risk-on meme vs risk-off cash  
3. **Black-Litterman views** — PRS/Timing as views with confidence  
4. **Memecoin overlay** — When `regime == MEME_HOT`, elevate PRS channel cap  

Output `targets.v1`:

```text
portfolio_id, ts, weights[], confidence, tier: T0|T1|T2,
meta: { prs, p_pump, timing_phase, canon_rules_fired[] }
```

### Finance canon integration

Every major decision traces to [FINANCE_CANON.md](FINANCE_CANON.md):

- **Margin of safety** — Skip if implied edge &lt; cost + tail buffer  
- **Kelly** — Size cap in Layer 3  
- **Livermore** — Timing engine pivots; sit in `ARMED` until line breaks  
- **Taleb** — Tail veto on illiquid concentration  

---

## “99% accuracy” — system definition

| Claim | Reality in OS |
|-------|----------------|
| User goal: 99% accuracy | **Tier-1 gate** at P≥0.99 + multi-model agreement |
| Win rate 99% | **Not promised** — track `precision@K`, live win rate |
| Process 99% | **Yes** — rules fire consistently; Layer 6 audits rule adherence |
| Calibration | Target Brier &lt; 0.12; recalibrate weekly on memes |

Promote strategies only when shadow mode beats thresholds in [layer-06](layer-06-observability.md).

---

## Alpha lifecycle

```mermaid
stateDiagram-v2
    [*] --> Research
    Research --> Backtest
    Backtest --> Shadow
    Shadow --> Live
    Live --> Demoted: IC breach OR precision collapse
    Demoted --> Research
```

Memecoin strategies: **max 7-day shadow** before revalidation (regime turnover).

---

## SLOs

| Metric | Target |
|--------|--------|
| PRS refresh | &lt; 500 ms (cloud), &lt; 50 ms (hot shard) |
| Tier-1 evaluation | &lt; 100 ms after PRS update |
| Timing signal | &lt; 20 ms (armed tokens) |
| Calibrator staleness | Retrain if Brier drifts &gt; 20% |

---

## Design rules

- **Calibrated probability or no trade** — Uncalibrated scores cannot arm Tier-1  
- **Timing without PRS is chase** — Block E3 ignition if PRS &lt; 0.65  
- **Provenance** — Every target lists PRS, models, timing rules, canon IDs  
- **Separate meme and equity books** — Isolated risk limits per book  
