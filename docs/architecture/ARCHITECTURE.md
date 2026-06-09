# Quantitative Trading OS — Full Stack Architecture

> **Tagline:** Real-time alpha · Risk-aware execution · Dev-grade infrastructure  
> **Memecoin mode:** Pump-readiness detection · Calibrated Tier-1 gates · Right-time buy/sell

This document is the **system-of-record** for the six-layer stack. Extended modules: [Memecoin pump alpha](layer-02-memecoin-pump-alpha.md), [Timing engine](layer-02-timing-engine.md), [Finance canon](FINANCE_CANON.md).

---

## System context

```mermaid
flowchart TB
    subgraph L1["Layer 1 — Market data"]
        WS[WebSocket / FIX feeds]
        TN[Tick normalizer]
        TS[(TimeSeries store)]
        ALT[Alt data bus]
    end
    subgraph L2["Layer 2 — Alpha"]
        SIG[Signal library]
        PRS[Pump readiness / PRS]
        TE[Timing engine]
        FAC[Factor model]
        ML[ML inference + calibrator]
        COM[Signal combiner + Tier-1 gate]
    end
    subgraph L1b["Layer 1 — Crypto feeds"]
        CH[Chain / DEX]
        SOC[Social velocity]
        SAFE[Token safety]
    end
    subgraph L3["Layer 3 — Risk"]
        PRE[Pre-trade checks]
        PNL[P&L / Greeks / VaR]
        OPT[Portfolio optimizer]
        CMP[Compliance]
    end
    subgraph L4["Layer 4 — Execution"]
        SOR[Smart order router]
        ALG[Execution algos]
        OMS[OMS / EMS]
        PST[Post-trade]
    end
    subgraph L5["Layer 5 — Platform"]
        BE[Backend services]
        FE[Frontend]
        INF[Infra / K8s]
        CICD[CI/CD]
    end
    subgraph L6["Layer 6 — Observability"]
        MON[Prometheus / Grafana]
        LAT[Latency profiler]
        BT[Backtest engine]
        DR[Drift detector]
    end

    WS --> TN --> TS
    ALT --> TS
    CH --> TS
    SOC --> PRS
    SAFE --> PRS
    TS --> SIG --> PRS --> ML --> COM
    PRS --> TE
    COM --> TE
    TE --> PRE --> OPT --> SOR --> ALG --> OMS --> PST
    TE -->|memecoin| DEX[DEX executor]
    DEX --> PST
    PRE --> PNL
    OPT --> CMP
    OMS --> MON
    PST --> PNL
    MON --> DR
    DR -.->|feedback| COM
    BT -.->|validate| SIG
    CICD -.->|shadow deploy| COM
```

**North-star:** Turn normalized market state + alt data into **risk-bounded target positions**, execute with best-ex and measurable slippage, and **close the loop** when alpha quality decays.

---

## Layer map (clickable)

| # | Layer | Responsibility | Deep dive |
|---|--------|----------------|------------|
| 1 | Market data ingestion | Clean ticks, OB depth, alt data | [layer-01-market-data.md](layer-01-market-data.md) |
| 2 | Alpha engine | PRS, timing, ML, Tier-1 gate, targets | [layer-02-alpha-engine.md](layer-02-alpha-engine.md) · [memecoin](layer-02-memecoin-pump-alpha.md) · [timing](layer-02-timing-engine.md) |
| 3 | Risk management | Gate, attribute, optimize, comply | [layer-03-risk.md](layer-03-risk.md) |
| 4 | Order execution | Route, slice, FIX, settle | [layer-04-execution.md](layer-04-execution.md) |
| 5 | Developer platform | APIs, UI, cloud, delivery | [layer-05-platform.md](layer-05-platform.md) |
| 6 | Observability + feedback | SLOs, backtest, drift → L2 | [layer-06-observability.md](layer-06-observability.md) |

---

## End-to-end data flow

1. **Ingest** — Multicast/WebSocket/FIX sessions receive ITCH, OPRA, consolidated NBBO, and broker drop copies. Tick normalizer assigns **exchange-time + receive-time + wire-time** (three clocks for latency attribution).
2. **Store** — Hot window in **kdb+** (or Redis Streams for smaller deployments); rollups to **InfluxDB**; alt data on **Kafka** topics keyed by symbol and source.
3. **Alpha** — Equities signals + **Pump Readiness Score (PRS)** on memecoins; calibrated ML; **timing engine** fires enter/exit; combiner + **Tier-1 gate (P≥0.99)** outputs targets ([finance canon](FINANCE_CANON.md)).
4. **Risk** — Pre-trade rejects or clips; live VaR/CVaR and Greeks update portfolio state; optimizer solves constrained mean-variance (or Black-Litterman); compliance stamps audit record.
5. **Execute** — SOR chooses venue; algo slices parent order; OMS sends FIX NewOrderSingle; fills return via ExecutionReport; post-trade reconciles to clearing.
6. **Learn** — Metrics and drift feed combiner weights and strategy promotion/demotion in CI shadow mode.

---

## Critical paths & latency budget

| Segment | Target | Implementation notes |
|---------|--------|----------------------|
| Feed → normalizer | &lt; 5 µs | Kernel bypass / pinned threads where co-lo |
| Normalizer → alpha (intraday) | &lt; 20 µs | In-process or shared-memory ring buffer |
| Alpha → risk → SOR decision | &lt; 15 µs | Pre-computed constraint matrices |
| SOR → wire (FIX) | &lt; 10 µs | C++/Rust session, zero-copy encode |
| **Total order-to-wire** | **&lt; 50 µs** | FPGA optional for cancel/replace storm |

Warm path (human dashboard, EOD risk): **gRPC + Kafka**, p99 &lt; 50 ms acceptable.

---

## Technology stack (canonical)

| Concern | Choices |
|---------|---------|
| Hot path | Rust, C++, optional FPGA |
| Services / orchestration | Go, gRPC, Kafka, Avro schemas |
| Cache / pub-sub | Redis |
| Time-series (HFT) | kdb+ |
| Time-series (analytics) | InfluxDB |
| ML | ONNX Runtime, GPU; models: LSTM, XGBoost, LLM features (batch) |
| Optimization | CVXPY / conic solvers behind risk service |
| UI | React, WebSockets, D3, TradingView |
| Infra | Kubernetes, Terraform, AWS; co-location for production HFT |
| Market connectivity | FIX 4.2 / 5.0, ITCH, OPRA |
| Observability | Prometheus, Grafana, structured audit logs |

---

## Security & compliance boundaries

- **Secrets:** HSM or cloud KMS for FIX certs and API keys; never in git.
- **Audit:** Immutable append-only log for every risk decision and order state transition (Reg T, PDT, firm limits).
- **Kill switch:** Layer 3 hard kill propagates to Layer 4 within one heartbeat; cancels all working orders and blocks new ones.
- **Network:** DMZ for market sessions; private mesh for internal gRPC.

---

## Deployment topology

```mermaid
flowchart LR
    subgraph Colo["Co-location (optional)"]
        FEED[Feed handlers]
        HOT[Alpha + Risk + SOR hot shard]
    end
    subgraph Cloud["AWS / K8s"]
        SVC[Go services]
        MLGPU[ML inference GPU pool]
        UI[React UI]
        BTENG[Backtest workers]
    end
    FEED --> HOT
    HOT -->|Kafka events| SVC
    SVC --> UI
    BTENG -->|shadow results| SVC
```

- **Shard by symbol group** on hot path to avoid lock contention.
- **Single writer** per order chain ID through OMS to preserve causality.

---

## Component index

See [COMPONENTS.md](COMPONENTS.md) for service names, owners, and interfaces.

---

## Related assets

- Reference diagram: `assets/` (Quantitative Trading OS — Full Stack Architecture)
- SLOs and alerting: [layer-06-observability.md](layer-06-observability.md)
