# Finance canon → system architecture

Classic books and frameworks are **not ornaments** — each becomes a module, metric, or gate in the OS. This is how Layer 2 (alpha) and Layer 3 (risk) inherit decades of market wisdom.

[← Full architecture](ARCHITECTURE.md)

---

## Canon map

| Book / author | Core idea | OS module | Metric / gate |
|---------------|-----------|-----------|----------------|
| **Graham & Dodd** — *Security Analysis* | Margin of safety, intrinsic vs price | `valuation-slice` (equities) | `mos_score` — only size when discount &gt; threshold |
| **Graham** — *Intelligent Investor* | Mr. Market mood swings | `sentiment-regime` | Buy fear / trim greed via composite fear-greed index |
| **Livermore** — *Reminiscences* | Pivots, line of least resistance, sit tight | [`timing-engine`](layer-02-timing-engine.md) | `pivot_break`, `add_on_pyramid` only in confirmed trend |
| **Edwards & Magee** — *Technical Analysis* | Trend, volume confirms price | `signal-lib` TA pack | Volume climax, breakout retest validity |
| **Murphy** — *Technical Analysis of Futures* | Intermarket, MA systems | `regime-classifier` | Risk-on/off tag drives combiner weights |
| **Schwager** — *Market Wizards* | Discipline, cut losses, let winners run | `timing-engine` exits | Hard stop + trailing; no averaging down on memes |
| **Douglas** — *Trading in the Zone* | Probabilistic mindset, edge + execution | Layer 6 calibration | Track **process quality** not single-trade outcome |
| **Thorp** — *Beat the Dealer / Market* | Kelly criterion, edge sizing | Layer 3 optimizer | Fractional Kelly cap (¼–½ Kelly max) |
| **Kahneman** — *Thinking, Fast and Slow* | Biases, overconfidence | `confidence-calibrator` | Shrink ML scores toward base rate |
| **Taleb** — *Fooled by Randomness / Black Swan* | Fat tails, blow-up risk | Layer 3 tail risk | CVaR, max loss per day, anti-martingale |
| **Lo** — *Adaptive Markets* | Efficiency varies by regime | `regime-classifier` + drift detector | Reweight signals when IC regime-shifts |
| **Mandelbrot** — *Misbehavior of Markets* | Vol clustering, scaling | Feature store | Hurst, realized vol windows |
| **Bodie, Kane, Marcus** — *Investments* | CAPM, APT, diversification | Factor model | Multi-factor exposure limits |
| **Grinold & Kahn** — *Active Portfolio Management* | IC, breadth, transfer coefficient | Signal combiner | IC-weighted ensemble |
| **Almgren & Chriss** — optimal execution | Impact vs urgency | Layer 4 IS algo | Implementation shortfall minimization |
| **Harris** — *Trading and Exchanges* | Microstructure, informed flow | DEX/order-flow features | Toxic flow score, spread recovery |
| **Nison** — *Japanese Candlestick* | Patterns (contextual) | TA pack (secondary) | Only when volume + trend confirm |
| **Crypto-native** — on-chain forensics | Wallets, liquidity, rugs | [`memecoin-intel`](layer-02-memecoin-pump-alpha.md) | Honeypot, LP lock, holder concentration |

---

## Unified decision stack (books → code)

```mermaid
flowchart TB
    subgraph Canon["Finance canon (this doc)"]
        G[Margin of safety]
        L[Pivot / trend / sit tight]
        T[Kelly + tail risk]
        K[Calibrated probability]
    end
    subgraph L2["Layer 2"]
        PRS[Pump readiness score]
        TE[Timing engine]
        COM[Signal combiner]
    end
    subgraph L3["Layer 3"]
        RISK[Risk + rug gates]
    end
    G --> COM
    L --> TE
    K --> PRS
    PRS --> TE --> COM
    COM --> RISK
    T --> RISK
```

**Rule:** No single book overrides risk. Livermore aggression **after** Taleb tail limits and Thorp sizing.

---

## What “99%” means in this system (important)

No honest system achieves **99% winning trades** on memecoins. The OS targets:

| Metric | Meaning | Design target |
|--------|---------|----------------|
| **Precision@K** | Of top K ranked coins per day, % that hit +X% within window | Maximize via backtest; report live |
| **Brier score** | Calibration of P(pump) | &lt; 0.12 on holdout |
| **Tier-1 gate** | Act only when `P_pump ≥ 0.99` *and* all safety gates pass | **Very few** trades, highest precision |
| **Process accuracy** | Signals fired when rules say so / total opportunities | → 99% **rule adherence**, not win rate |

The **0.99 probability threshold** is a **conviction filter** (top decile of model certainty), not a promise of 99% profits. Win rate is measured and published in Layer 6.

---

## Reading order for implementers

1. Grinold & Kahn → combiner IC weights  
2. Thorp + Taleb → Layer 3 sizing and tail caps  
3. Livermore + Schwager → timing engine  
4. Harris + Lo → microstructure + regime  
5. Memecoin intel doc → crypto-specific pumps  
