# Component index

Deployable units and primary interfaces. Status: **design** (pre-implementation).

| ID | Component | Layer | Lang | Ingress | Egress |
|----|-----------|-------|------|---------|--------|
| `feed-gateway` | WebSocket / multicast ingest | 1 | C++/Rust | Vendor feeds | `tick-normalizer` |
| `tick-normalizer` | Timestamp, VWAP, OB depth | 1 | Rust | Raw ticks | kdb+, Kafka `ticks.v1` |
| `chain-ingest-sol` | Solana swaps, pools | 1 | Rust | Geyser/RPC | `chain.trades.v1` |
| `chain-ingest-evm` | EVM DEX logs | 1 | Rust | RPC | `chain.trades.v1` |
| `social-velocity` | X, Telegram slopes | 1 | Go/Python | APIs | `social.velocity.v1` |
| `token-safety-scanner` | Honeypot, LP, deployer | 1 | Go | RugCheck, sim | `token.safety.v1` |
| `wallet-graph-indexer` | Smart money labels | 1 | Python | Chain | Feature store |
| `ts-writer` | TimeSeries persistence | 1 | Go | Kafka | kdb+, Influx |
| `alt-data-bus` | News, sentiment, options flow | 1 | Go | APIs, streams | Kafka `alt.v1` |
| `signal-lib` | Momentum, MR, meme breakout | 2 | Rust/Python | Ticks, chain | Kafka `signals.raw` |
| `pump-readiness` | PRS + phase state machine | 2 | Rust | Chain, social, safety | Kafka `pump.prs.v1` |
| `timing-engine` | Enter/exit rules | 2 | Rust | PRS, OHLCV, timing config | Kafka `timing.v1` |
| `confidence-calibrator` | Platt/isotonic | 2 | Python | Raw ML scores | Calibrated P |
| `factor-model` | PCA, Barra, crypto factors | 2 | Python | Returns, exposures | gRPC FactorService |
| `ml-inference` | XGB, LSTM, GNN, LLM | 2 | Python/C++ | Features | gRPC InferService |
| `signal-combiner` | IC-weighted + Tier-1 gate | 2 | Rust | Signals + ML + PRS | Kafka `targets.v1` |
| `pre-trade` | Limits, rug veto, kill | 3 | Go | Targets, safety | Allow/deny + clip |
| `risk-engine` | VaR, CVaR, Greeks, DD | 3 | Go/Python | Positions, vol surface | gRPC RiskService |
| `portfolio-optimizer` | MV, Kelly cap | 3 | Python | Targets + constraints | Adjusted weights |
| `compliance` | Reg T, PDT, audit | 3 | Go | Orders, accounts | Audit stream |
| `smart-router` | Best-ex, venue rank | 4 | C++/Rust | Child orders | Venue sessions |
| `dex-executor` | Jupiter, Jito, slippage | 4 | Rust | timing.v1 | Swaps, fills |
| `exec-algos` | TWAP, VWAP, POV, IS | 4 | C++/Rust | Parent orders | Child slices → SOR |
| `oms-ems` | FIX 4.2/5.0, drop copy | 4 | C++/Go | Internal orders | FIX, prime broker |
| `post-trade` | Clear, reconcile | 4 | Go | Fills | Ledger, reports |
| `api-gateway` | gRPC/REST edge | 5 | Go | UI, tools | Internal mesh |
| `dashboard` | React + Pump Radar | 5 | TS/React | WebSocket | api-gateway |
| `infra` | K8s, Terraform, AWS | 5 | HCL/YAML | — | Clusters |
| `cicd` | Shadow backtest gates | 5 | GHA | Git push | Promote/deny |
| `metrics` | Prometheus exporters | 6 | mixed | All services | Prometheus |
| `latency-profiler` | ns timestamps | 6 | Rust/C++ | Hot path hooks | Traces / logs |
| `backtest-engine` | Vectorbt / meme replay | 6 | Python | History, params | Reports |
| `drift-detector` | IC, precision@K, Brier | 6 | Python | Metrics + PnL | Alerts → combiner |

## Kafka topic contract (sketch)

| Topic | Key | Payload |
|-------|-----|---------|
| `ticks.v1` | symbol | Avro: bid, ask, sizes, ts_exch, ts_recv |
| `chain.trades.v1` | instrument_id | Avro: side, size, price, pool, ts |
| `chain.pool.v1` | pool_id | Avro: liquidity, locked, reserves |
| `social.velocity.v1` | instrument_id | Avro: slopes, mention_count |
| `token.safety.v1` | instrument_id | Avro: honeypot, taxes, top10_pct |
| `pump.prs.v1` | instrument_id | Avro: prs, phase, p_pump |
| `timing.v1` | instrument_id | Avro: phase, enter, exit, stops |
| `alt.v1` | symbol | Avro: source, score, text_ref |
| `signals.raw` | symbol, strategy_id | Avro: score, horizon, ts |
| `targets.v1` | portfolio_id | Avro: weights[], tier, confidence |
| `orders.v1` | order_id | Avro: state machine events |
| `audit.v1` | account_id | Avro: compliance decisions |

## gRPC services (sketch)

- `marketdata.v1.MarketDataService` — Subscribe OB, trades, chain
- `alpha.v1.AlphaService` — Get targets, PRS watchlist, force refresh
- `alpha.v1.PumpRadarService` — Stream PRS phases, Tier-1 candidates
- `timing.v1.TimingService` — Stream enter/exit states
- `risk.v1.RiskService` — PreTradeCheck, GetVaR, KillSwitch, MemeBookStatus
- `execution.v1.ExecutionService` — SubmitParent, DEXSwap, Cancel, Status
