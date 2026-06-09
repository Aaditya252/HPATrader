# Layer 4 — Order execution

[← Layer 3](layer-03-risk.md) · [Full architecture](ARCHITECTURE.md) · **Next:** [Layer 5 — Platform](layer-05-platform.md)

## Purpose

Turn approved risk intent into **fills at best ex** with minimal slippage, full FIX traceability, and clean settlement — **equities via FIX**, **memecoins via DEX** with MEV-aware routing.

## Components

### Smart order router (SOR)

| Input | Logic |
|-------|--------|
| Symbol liquidity profile | Venue ranking by historical fill quality |
| Order size vs ADV | Dark pool eligibility |
| Urgency / algo type | Aggressive vs passive preference |
| Fees/rebates | Net cost model per venue |

Outputs: route table (venue, %, limit/market policy). **Best-ex** documentation stored per child for regulatory inquiry.

### Execution algos

| Algo | Behavior |
|------|----------|
| **TWAP** | Uniform time slices |
| **VWAP** | Volume curve from Layer 1 VWAP accumulators |
| **POV** | Target % of market volume |
| **Implementation shortfall** | Balance urgency vs impact; adaptive participation |

Parent/child order model:

- Parent = strategy intent (risk-approved)
- Children = SOR-bound slices with own `ClOrdID` chain

### DEX execution (memecoins)

| Capability | Implementation |
|------------|----------------|
| **Aggregation** | Jupiter (Solana), 0x/1inch (EVM) |
| **Priority** | Jito bundles / private RPC when latency-critical |
| **Slippage** | Dynamic cap from pool depth + urgency (timing tier) |
| **Snipe mode** | Tier-1 only; single-shot with timeout cancel |
| **MEV guard** | Sandwich detection → pause or raise min out |

Service: `dex-executor` consumes `timing.v1` `ENTER_LONG` / `EXIT_ALL`.

### OMS / EMS (equities)

- **FIX 4.2 / 5.0** — NewOrderSingle, Cancel, Replace, ExecutionReport, OrderCancelReject
- **Drop copy** — Secondary session mirrors fills for reconciliation
- **Prime broker gateways** — Credit, locate (short), multi-asset routing

State machine: `PendingNew → New → PartiallyFilled → Filled | Canceled | Rejected`

**Idempotency:** `ClOrdID` + `OrigClOrdID` dedup on retry storms.

### Post-trade

1. **Clearing** — Match street vs house fills
2. **DTC/DTCC** — Settlement instructions (equities)
3. **Reconciliation** — Broker statements vs internal ledger; break workflow

Publishes fills to Kafka `orders.v1` → Layer 3 P&L and Layer 6 metrics.

## Execution path (latency)

```mermaid
sequenceDiagram
    participant R as Risk (L3)
    participant A as Exec algos
    participant S as SOR
    participant O as OMS/FIX
    participant M as Market

    R->>A: Parent order
    A->>S: Child slice
    S->>O: Route decision
    O->>M: FIX NewOrderSingle
    M-->>O: ExecutionReport
    O-->>R: Fill event
```

## SLOs

| Metric | Target |
|--------|--------|
| Order-to-wire | &lt; 50 µs (hot) |
| Cancel-to-wire | &lt; 50 µs |
| Reconciliation | T+0 breaks &lt; 0.1% notional |
| Fill reporting | &lt; 1 ms internal after ER |

## Failure modes

- **Venue reject** — SOR failover to next venue; alert if all fail
- **FIX session down** — Queue with cap; kill switch if queue age exceeded
- **Partial fills** — Algo adjusts remaining; respect min lot and odd-lot rules
