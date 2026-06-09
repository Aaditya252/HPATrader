# Services (implementation scaffold)

Maps 1:1 to [COMPONENTS.md](../docs/architecture/COMPONENTS.md). Implement hot-path services in `rust/` or `cpp/` subfolders per team convention.

```
feed-gateway/       # Layer 1
tick-normalizer/
ts-writer/
alt-data-bus/
chain-ingest-sol/   # Layer 1 crypto
social-velocity/
token-safety-scanner/
signal-lib/         # Layer 2
pump-readiness/     # PRS + phases
timing-engine/      # Right-time buy/sell
confidence-calibrator/
ml-inference/
signal-combiner/
dex-executor/       # Layer 4 memecoins
pre-trade/          # Layer 3
risk-engine/
portfolio-optimizer/
compliance/
smart-router/       # Layer 4
exec-algos/
oms-ems/
post-trade/
api-gateway/        # Layer 5
```

**Running now:** `pump-readiness`, `timing-engine`, `token-safety`, `mock-feed`, `chain-ingest-dexscreener`, `pre-trade`, `api-gateway` — see `../scripts/run_dev.ps1`.

**Live data (Phase 4):** `chain-ingest-dexscreener` :8006 — DexScreener boosts → PRS pipeline.

**Event bus (Phase 3):** Kafka topics `pump.prs.v1`, `timing.v1`, `pipeline.tick.v1`, `pump.radar.v1` on Redpanda `:19092`.

Start with **mock-feed → pipeline → Redis + Kafka → api-gateway** for paper trading mode.
