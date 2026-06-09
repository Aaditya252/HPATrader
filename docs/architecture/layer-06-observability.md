# Layer 6 — Observability & feedback loop

[← Layer 5](layer-05-platform.md) · [Full architecture](ARCHITECTURE.md)

## Purpose

**See everything, prove everything, fix alpha before it costs money.** Close the loop from production metrics back to Layer 2 weights and Layer 5 promotion gates.

## Components

### Monitoring (Prometheus + Grafana)

| Domain | Example metrics |
|--------|-----------------|
| **Feeds** | `tick_gap_total`, `normalizer_latency_ns` |
| **Alpha** | `signal_ic_rolling`, `combiner_output_hz` |
| **Memecoin** | `prs_histogram`, `tier1_precision_at_5`, `pump_brier_score`, `timing_mfe_mae` |
| **Risk** | `pretrade_reject_total`, `var_1d_usd` |
| **Execution** | `slippage_bps`, `fill_rate`, `cancel_latency_ns` |
| **Platform** | `kafka_lag`, `grpc_error_rate` |

Dashboards: Trader desk, Risk war room, SRE golden signals (latency, traffic, errors, saturation).

**Uptime target:** 99.99% — error budget policy ties to deploy freeze.

### Latency profiler

- Nanosecond **hardware timestamps** on hot path (TSC or PHC)
- Trace points: `feed_recv`, `normalize_out`, `alpha_out`, `risk_out`, `fix_send`
- Flamegraphs for warm path; **histogram SLOs** in Prometheus

Alert: p99 order-to-wire &gt; 50 µs for 5 min → page SRE + disable non-critical workloads.

### Backtest engine

| Engine | Use |
|--------|-----|
| **Vectorbt** | Fast vectorized research |
| **Zipline** | Event-driven realism |
| **Custom** | Tick replay from kdb+ archive |

Inputs: historical ticks, alt data, transaction cost model, borrow fees.

Outputs: Sharpe, max DD, turnover, IC decay curves → CI thresholds.

**Continuous validation:** Nightly full-universe backtest vs last prod commit; diff report to Slack.

### Drift detector

Monitors live vs expected:

| Signal | Threshold action |
|--------|------------------|
| **IC decay** | Rolling 20d IC &lt; floor → down-weight in combiner |
| **precision@K collapse** | Live precision@5 &lt; backtest floor → disable Tier-1 |
| **Brier drift** | Calibration error &gt; 20% → recalibrate + shadow only |
| **Sharpe drop** | 60d Sharpe &lt; threshold → shadow demotion alert |
| **Slippage drift** | Realized vs model &gt; X bps → pause algo class |
| **Feature distribution** | PSI &gt; limit → ML model stale flag |

**Feedback loop (dashed arrow in diagram):**

```mermaid
flowchart LR
    DR[Drift detector] -->|weight overrides| COM[Signal combiner L2]
    DR -->|CI block| CICD[Layer 5 CI/CD]
    BT[Backtest engine] -->|nightly| DR
    MON[Prometheus] --> DR
```

## Alerting tiers

| Severity | Example | Response |
|----------|---------|----------|
| P1 | Kill switch, FIX down | Immediate human + auto safe mode |
| P2 | IC breach, VaR limit | Risk desk within 15 min |
| P3 | Kafka lag, UI errors | Next business day |

## SLO summary (system-wide)

| SLO | Target |
|-----|--------|
| Availability | 99.99% |
| Order-to-wire | &lt; 50 µs p99 (hot) |
| Data loss | Zero for audit and order state |
| Mean time to detect alpha decay | &lt; 1 trading day |

## Runbooks (stubs)

- `RUNBOOK-feed-gap.md` — Resync procedure
- `RUNBOOK-kill-switch.md` — Activate/deactivate dual control
- `RUNBOOK-ic-decay.md` — Demote strategy, notify PM
