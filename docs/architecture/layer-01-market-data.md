# Layer 1 — Market data ingestion

[← Full architecture](ARCHITECTURE.md) · **Next:** [Layer 2 — Alpha engine](layer-02-alpha-engine.md)

## Purpose

Turn chaotic vendor wire format into **canonical, clock-aligned, queryable market state** that Layer 2 can consume without feed-specific logic.

## Components

### WebSocket / protocol feeds

| Protocol | Typical use | Notes |
|----------|-------------|--------|
| **ITCH** | Nasdaq depth, trades | Binary, sequenced; gap recovery required |
| **OPRA** | Options quotes/trades | High symbol cardinality; shard by underlying |
| **FIX** | Broker drops, some equities | Session-level heartbeats; 4.2 vs 5.0 dialect map |
| **Consolidated** | NBBO, SIP | Cross-venue arbitration in normalizer |

**Sessions:** One process per feed handler; CPU affinity; no GC on hot path (Rust/C++).

### Tick normalizer

Responsibilities:

1. **Symbol mapping** — Vendor symbology → internal `instrument_id`
2. **Timestamps** — `ts_exchange`, `ts_gateway_recv`, `ts_normalized` (nanoseconds)
3. **VWAP accumulators** — Per-interval for execution algos (Layer 4)
4. **Order book** — Price-level depth with sequence validation; stale book detection
5. **Out-of-order handling** — Buffer or drop with metric `tick_gap_total`

Output: unified **Tick** and **BookUpdate** Avro records on Kafka; synchronous ring buffer to co-located alpha shard.

### TimeSeries store

| Store | Role | Retention |
|-------|------|-----------|
| **kdb+** | Tick/trade hot store, join queries | Hours–days hot, archive to S3 |
| **Redis** | Latest quote, position cache, pub/sub fanout | TTL per key class |
| **InfluxDB** | Aggregated OHLCV, monitoring dashboards | Months |

**Write path:** `ts-writer` batches from Kafka; dual-write only on warm path to avoid hot-path blocking.

### Alt data bus

Parallel pipeline (does not block tick path):

- **News** — Headlines, entity linking to symbols
- **Sentiment** — NLP scores (batch near-line; stream for breaking)
- **Options flow** — Unusual activity, gamma exposure proxies

Topic: `alt.v1`, keyed by symbol. Layer 2 subscribes with **staleness SLA** (e.g. ignore sentiment &gt; 5 min old for intraday).

## Data quality SLOs

| Metric | Target |
|--------|--------|
| Feed gap detection | &lt; 100 ms |
| Normalizer p99 | &lt; 50 µs per tick |
| Book consistency | Zero crossed markets after normalize |
| Alt data lag | p95 &lt; 2 s for streaming sources |

## Failure modes

- **Sequence gap** — Pause symbol, resync snapshot + incremental
- **Clock skew** — Reject if `ts_exchange` &gt; `ts_recv` + threshold
- **Feed failover** — Secondary vendor; mark `feed_source` on each tick for attribution

## Crypto & memecoin feeds

Dedicated ingest (parallel to equities; never blocks ITCH path):

| Source | Data | Service |
|--------|------|---------|
| **Solana Geyser / RPC** | Swaps, pool init, mint events | `chain-ingest-sol` |
| **Ethereum / Base** | Uniswap logs, mempool hints | `chain-ingest-evm` |
| **DexScreener / Birdeye** | OHLCV, pair metadata | `dex-market-api` |
| **Pump.fun / Raydium** | Launch curve, bonding progress | `launchpad-watcher` |
| **Wallet labels** | Smart money, deployers, CEX hot | `wallet-graph-indexer` |
| **Social** | X/Twitter, Telegram velocity | `social-velocity` |
| **Safety** | GoPlus, RugCheck, honeypot sim | `token-safety-scanner` |

Normalizer outputs:

- `chain.trades.v1` — `instrument_id`, side, size, price, pool, ts  
- `chain.pool.v1` — reserves, liquidity_usd, lp_locked, mint_authority  
- `social.velocity.v1` — mention_count, slope_5m, slope_1h, influencer_score  
- `token.safety.v1` — honeypot, sell_tax, top10_pct, dev_sell_flag  

**Latency:** Social/safety may lag 1–5 s; trades target &lt; 200 ms to PRS engine.

## Interfaces (downstream)

- Kafka: `ticks.v1`, `book.v1`, `alt.v1`, `chain.*`, `social.velocity.v1`, `token.safety.v1`
- gRPC: `marketdata.v1` snapshot subscription for UI and risk
- Pump alpha: [layer-02-memecoin-pump-alpha.md](layer-02-memecoin-pump-alpha.md)
