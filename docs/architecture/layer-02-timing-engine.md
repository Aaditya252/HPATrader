# Timing engine — right-time buy & sell

[← Layer 2 overview](layer-02-alpha-engine.md) · [Memecoin PRS](layer-02-memecoin-pump-alpha.md) · [Finance canon](FINANCE_CANON.md)

## Purpose

Convert “this coin **will** move” (PRS / alpha) into “**now** enter” and “**now** exit” — Livermore pivots, volume confirmation, and systematic profit-taking.

---

## Architecture

```mermaid
stateDiagram-v2
    [*] --> FLAT
    FLAT --> WATCH: PRS > 0.35
    WATCH --> ARMED: PRS > 0.65 AND P_pump rising
    ARMED --> LONG: entry_trigger
    LONG --> SCALE: add_on_rules
    LONG --> EXIT_PARTIAL: target_1_hit
    EXIT_PARTIAL --> FLAT: exit_trigger OR stop
    SCALE --> LONG: pyramid OK
    LONG --> FLAT: hard_stop OR rug_veto
```

Service: `timing-engine` (Rust hot path for armed tokens; Go for config).

---

## Entry rules (buy the right time)

| Rule ID | Name | Logic (canonical source) |
|---------|------|---------------------------|
| E1 | **Pivot break** | Close &gt; N-period high + volume &gt; 1.5× avg (Edwards/Magee, Livermore) |
| E2 | **Pullback hold** | Retest broken resistance as support; buy bid stack recovery (Murphy) |
| E3 | **Ignition candle** | 1m range &gt; 2σ + buy ratio &gt; 70% + PRS ≥ 0.85 (memecoin) |
| E4 | **No chase** | Reject if spread &gt; X bps or price &gt; Y% above VWAP(5m) (discipline) |
| E5 | **Social confirm** | Social velocity slope &gt; 0 **after** on-chain lead (Lo: adaptive info speed) |

**Composite entry:** `ENTER_LONG` when ≥ 2 of {E1,E2,E3} AND E4 pass AND E5 optional boost.

### Entry sizing (Thorp / Graham)

- Base size from Layer 3 fractional **Kelly** on edge estimate  
- Memecoin cap: `min(kelly_size, max_meme_notional, liquidity_pct_cap)`  
- **Never** full Kelly on single illiquid name  

---

## Exit rules (sell the right time)

| Rule ID | Name | Logic |
|---------|------|--------|
| X1 | **Hard stop** | −8% to −15% from entry (config; Schwager: cut losses) |
| X2 | **Trailing stop** | Chandelier or ATR trail; tighten in `BLOW_OFF` |
| X3 | **Target ladder** | +30% sell 33%, +60% sell 33%, runner 34% (let winners run) |
| X4 | **Time stop** | No progress in T minutes → exit (theta on hype) |
| X5 | **PRS decay** | PRS slope negative 3 consecutive ticks |
| X6 | **Volume climax** | Volume Z &gt; 3 + upper wick &gt; body (Nison + Harris exhaustion) |
| X7 | **Rug veto** | Any safety flip → market sell all |

**Composite exit:** Any of X1, X7 immediate; X3 partials; X2/X5/X6 for runner.

---

## Memecoin-specific timing

| Pattern | Action |
|---------|--------|
| **First green after dip** | E2 primary in `ACCUMULATION` |
| **Vertical green** | E3 only if Tier-1 gate; else skip (too late) |
| **Dev wallet move** | X7 instant |
| **Liquidity drain** | X7 instant |
| **Top wallet distribution** | X5 + X2 tighten |

---

## Signals API

```protobuf
// timing.v1
message TimingState {
  string instrument_id = 1;
  enum Phase { FLAT WATCH ARMED LONG SCALE EXIT_PARTIAL }
  Phase phase = 2;
  bool enter_long = 3;
  bool exit_all = 4;
  bool exit_partial = 5;
  double stop_price = 6;
  double trail_distance = 7;
  repeated string fired_rules = 8;
}
```

Published to Kafka `timing.v1` and gRPC stream for UI markers on TradingView overlays.

---

## Accuracy & calibration

| KPI | Role |
|-----|------|
| **Entry quality** | MFE/MAE in first 15m after signal |
| **Exit quality** | % of peak captured (schwager “exit too early” vs “give back”) |
| **Timing IC** | Rank correlation: signal time vs forward return |

Tier-1 entries target **top quintile** forward returns; measured in Layer 6, not assumed.

---

## Interaction with equities mode

Same engine, different feature flags: equities disable E3 memecoin ignition; use ITCH order-flow instead of DEX buy ratio.
