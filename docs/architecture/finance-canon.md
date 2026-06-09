# Finance canon → system architecture

[← Full architecture](ARCHITECTURE.md)

Classical and quantitative finance literature mapped to **concrete modules** in this OS. The goal is not name-dropping — each book supplies a **decision rule, risk constraint, or validation method** wired into Layers 2–4 and the timing engine.

---

## Canon map

| Work / author | Core idea | OS module | Implementation |
|---------------|-----------|-----------|----------------|
| **Graham** — *Security Analysis*, *Intelligent Investor* | Margin of safety, intrinsic value | `rug-screen` (L1/L2) | Min liquidity, max insider %, contract audit score before any meme enters universe |
| **Livermore** — *Reminiscences* | Trend + pivot (“line of least resistance”) | `trend-pivot` signal | Breakout above N-period high with volume confirmation; never fade first leg |
| **Wyckoff** | Accumulation → markup → distribution | `phase-detector` | Volume spread analysis (VSA), range compression score, “spring” detection on DEX |
| **Markowitz** | Mean-variance efficiency | `portfolio-optimizer` (L3) | Already in risk layer; meme book capped via max weight |
| **Fama–French** | Factor premia | `factor-model` | Size, momentum, liquidity factors; crypto analogs (mcap, age, vol) |
| **Black–Scholes / Hull** | Volatility as price of risk | `vol-regime` | Regime tag switches signal ensemble; wide spreads = no entry |
| **Thorp** — *Beat the Dealer* | Quantified edge, Kelly | `position-sizer` (L3) | `f* = edge / variance`; hard cap at quarter-Kelly for memes |
| **Soros** — *Alchemy of Finance* | Reflexivity (price ↔ narrative) | `reflexivity-monitor` | Social velocity vs price divergence → exit when narrative lags price |
| **Taleb** — *Antifragile*, *Black Swan* | Tail risk, barbell | `tail-risk` (L3) | CVaR limits, kill switch, never full size on un-audited contracts |
| **Kahneman** | Crowding, overconfidence | `crowding-index` | Penalize PRS when mention count spikes faster than unique wallets |
| **Lo** — *Adaptive Markets* | Strategies decay; regimes shift | `regime-switch` (L2), drift (L6) | HMM on vol/liquidity; auto demote signals when IC decays |
| **Schwager** — *Market Wizards* | Risk first, discipline | `playbook-gates` | Max daily loss, mandatory stops, no revenge sizing |
| **Carver** — *Systematic Trading* | Forecast + vol targeting | `vol-target-overlay` | Scale position inversely to realized vol |
| **López de Prado** — *Advances in Financial ML* | Purged CV, **meta-labeling** | `timing-engine` | Primary model = pump probability; meta-model = **act now vs wait** |
| **O’Hara** — *Market Microstructure* | Informed flow, spreads | `flow-toxicity` | Buy/sell imbalance, effective spread, VPIN-style bucketed imbalance |
| **Jegadeesh & Titman** | Momentum | `momentum-meme` | 1h–24h return rank with liquidity filter |
| **Bollen et al. / social finance** | Sentiment predicts returns | `social-alpha` | X/Telegram velocity features in alt bus |

---

## Unified decision stack (meme + traditional)

```mermaid
flowchart TD
    G[Graham rug screen] --> W[Wyckoff phase]
    W --> L[Livermore trend/pivot]
    L --> O[O'Hara flow toxicity]
    O --> S[Soros reflexivity]
    S --> P[López de Prado meta-label]
    P --> T[Thorp Kelly size]
    T --> TB[Taleb tail cap]
    TB --> ORD[Order L4]
```

**Rule:** Lower layers are **hard gates**; upper layers are **scores and sizing**. A coin can score high on momentum but **never trade** if Graham rug screen fails.

---

## What “best-in-class” means here (honest)

No book — and no ML stack — delivers **99% prediction accuracy** on meme pumps. Markets are adversarial and non-stationary. This OS targets:

| Metric | Target (calibrated, backtested) |
|--------|----------------------------------|
| **Precision@K** | Top 20 PRS-ranked coins/day: maximize % that achieve +X% within Y hours |
| **Timing hit rate** | Meta-label “enter now” events: &gt; baseline random **with statistical significance** |
| **Brier score / calibration** | Predicted probabilities match realized frequencies (reliability diagram) |
| **False pump rate** | Rug/honeypot catches &gt; 99% of *known scam patterns* in labeled set (detection ≠ profit) |

Promote strategies only when Layer 6 shadow mode confirms **out-of-sample** edge, not in-sample accuracy.

---

## Reading order for implementers

1. López de Prado — meta-labeling & validation (timing engine)
2. Lo — regime adaptation (combiner + drift)
3. Thorp + Taleb — sizing and tail limits (risk)
4. Wyckoff + Livermore — pump phase & trend (signal lib)
5. Graham — rug screen (universe filter)

**Deep dives:** [Pump readiness](alpha-crypto-memecoin.md) · [Timing engine](timing-engine.md) · [Alpha engine](layer-02-alpha-engine.md)
