# Layer 3 — Risk management

[← Layer 2](layer-02-alpha-engine.md) · [Full architecture](ARCHITECTURE.md) · **Next:** [Layer 4 — Execution](layer-04-execution.md)

## Purpose

**Nothing leaves without a risk stamp.** Convert alpha targets into **compliant, bounded orders** with real-time attribution and a hard kill switch.

## Components

### Pre-trade checks

Executed synchronously on every target delta (and again at order submit):

| Check | Action |
|-------|--------|
| **Notional limits** | Per symbol, sector, account; clip or reject |
| **Concentration** | Max % ADV, max single-name weight |
| **Leverage / margin** | Reg T preview, house excess |
| **Hard kill switch** | Global flag → reject all new risk, cancel working (Layer 4) |
| **Memecoin book cap** | Max % NAV in meme book (default 5–15%) |
| **Rug veto** | `token.safety.v1` fail → block + flatten if held |
| **Liquidity floor** | Min pool USD; max position = % of 5m volume |
| **Deployer blacklist** | Known scam deployers → hard reject |
| **Daily loss limit (Taleb)** | −X% day → kill meme book for 24h |

Latency budget: **&lt; 10 µs** on hot path (pre-computed limit tables in memory). Memecoin safety checks: **&lt; 50 ms** (cached scanners).

### Memecoin sizing (Thorp)

- **Fractional Kelly** — Cap at ¼ Kelly on Tier-1; ⅛ Kelly on Tier-2 probes  
- **Anti-martingale** — No add after stop hit same session (Douglas/Schwager)  
- **Max slippage budget** — Order size reduced if est. impact &gt; Y bps  

### P&L attribution

Real-time portfolio state:

- **Greeks** — Δ, Γ, Θ, ν by position (options via vol surface from Layer 1/2)
- **VaR** — Historical simulation or parametric (1d 95/99%)
- **CVaR** — Tail expectation beyond VaR threshold
- **Drawdown** — Peak-to-trough vs high-water mark; triggers de-risk rules

Updates on **every fill** and **mark tick** for liquid names; less frequent marks for illiquid.

### Portfolio optimizer

| Model | Solver | Constraints |
|-------|--------|-------------|
| **Mean-variance** | CVXPY → conic backend | Box, sector, beta neutrality |
| **Black-Litterman** | Views from combiner confidence | Turnover penalty |

Inputs: alpha targets (expected return proxy), covariance from factor model, current positions, costs.

Output: **adjusted weights** → child order deltas for Layer 4.

Warm restart: cache factorization of covariance; update only on vol shock or schedule.

### Compliance

- **Reg T** — Settlement funds, margin calls
- **Pattern day trader** — Day-trade count per account
- **Audit logs** — Immutable `audit.v1`: who, what limit, pass/fail, timestamps

## Risk decision flow

```mermaid
flowchart TD
    T[Target weights from L2] --> PRE[Pre-trade]
    PRE -->|fail| REJ[Reject + alert]
    PRE -->|pass| OPT[Optimizer]
    OPT --> CMP[Compliance]
    CMP -->|pass| ORD[Order intent to L4]
    CMP -->|fail| REJ
    KILL[Kill switch] --> PRE
    KILL --> ORD
```

## Kill switch propagation

1. Operator or automated breach sets `risk.kill=true` in Redis (single source of truth)
2. `pre-trade` rejects new exposure within **one heartbeat** (&lt; 100 ms cloud; &lt; 1 ms co-lo)
3. `oms-ems` receives **mass cancel** list for all working orders
4. Audit event `KILL_ACTIVATED` with reason code

## SLOs

| Metric | Target |
|--------|--------|
| Pre-trade p99 | &lt; 15 µs (hot), &lt; 5 ms (warm) |
| VaR refresh | Every 1 s (intraday book) |
| Audit durability | RPO 0 (sync replicate or quorum write) |

## Failure posture

- **Fail closed** — If risk service unreachable, **no new orders**
- **Degraded optimizer** — Fall back to clip-to-limits without MV step (logged)
- **Dispute path** — Compliance override requires dual control + audit entry
