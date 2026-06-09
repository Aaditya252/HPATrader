# Architecture principles

## Broker DNA (Layer 2 + 4)

- **P&L is the scoreboard** — Every signal and algo has attributed P&L and slippage; unmeasured edge does not ship.
- **Speed is a feature** — Latency budgets are product requirements, not afterthoughts.
- **Conviction with limits** — Aggressive sizing only after risk optimizer and compliance pass.

## Engineer DNA (Layer 5 + 6)

- **Schema-first events** — Kafka + Avro; breaking changes require version bump and dual consume period.
- **Shadow before live** — No strategy touches capital without shadow IC/slippage parity window.
- **Fail closed on risk** — Unknown risk state means no new risk.
- **Observable by default** — Every service exports RED metrics + business KPIs on day one.

## Split hot vs warm path

| Path | Latency | Languages | Storage |
|------|---------|-----------|---------|
| Hot | µs | Rust, C++ | Memory, kdb+, ring buffers |
| Warm | ms | Go, gRPC | Kafka, Redis, Postgres |
| Cold | s–min | Python | S3, Influx, warehouse |

Never block hot path on cold path I/O.
