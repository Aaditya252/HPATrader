# Layer 5 — Developer platform

[← Layer 4](layer-04-execution.md) · [Full architecture](ARCHITECTURE.md) · **Next:** [Layer 6 — Observability](layer-06-observability.md)

## Purpose

Ship and operate the trading OS like a **tier-1 product engineering org**: typed APIs, observable services, safe releases, terminal-grade UI.

## Backend

| Tier | Stack | Responsibility |
|------|-------|----------------|
| **Hot** | Rust, C++ | Feed, normalize, alpha shard, SOR, FIX session |
| **Warm** | Go | OMS orchestration, API gateway, compliance, writers |
| **Analytics** | Python | Factors, ML training, optimizer research |

**Messaging:** Kafka (event bus), Avro schemas in `libs/schemas/`, Schema Registry.

**RPC:** gRPC between services; protobuf definitions versioned (`v1`, `v2` parallel run).

## Frontend

**Bloomberg-meets-modern-terminal:**

- **React** — Layout, workspaces, watchlists
- **WebSockets** — Streaming quotes, orders, risk from `api-gateway`
- **D3** — Custom risk/P&L visualizations
- **TradingView** — Charting widget (or Lightweight Charts fork)

Role-based views: trader (execution), risk (limits, VaR), dev (deploy, shadow status).

### Pump Radar (memecoin)

- Universe scanner sorted by **PRS** and phase (`ACCUMULATION` / `PRE_PUMP` / `IGNITION`)
- Tier-1 **arm/disarm** with live P(pump), safety checklist, timing state
- Overlays on charts: entry/exit markers from `timing.v1`
- Alert channels: Discord/Telegram/webhook on Tier-1 + timing `ENTER_LONG`

## Infrastructure

| Piece | Tooling |
|-------|---------|
| Orchestration | Kubernetes (EKS) |
| IaC | Terraform (VPC, EKS, MSK, RDS, GPU nodes) |
| Secrets | AWS KMS + External Secrets Operator |
| Co-location | Bare metal or cross-connect; K8s only for control plane |
| **FPGA (optional)** | FIX encode, CRC, tick filter — only when µs matter |

**Environments:** `dev` → `staging` (production-like feeds, paper) → `prod` (live).

Network: market sessions in DMZ; internal mesh mTLS (service mesh optional).

## CI/CD

**GitHub Actions** pipeline:

1. Lint + unit tests per service
2. **Backtest gate** — Layer 6 engine on PR (min Sharpe, max DD thresholds)
3. **Shadow mode deploy** — Strategy runs parallel to prod without capital; compare IC/slippage
4. Manual promote with risk signoff

Artifact: container images + Helm charts; GitOps (Argo CD) optional.

## Developer experience

- Local: Docker Compose (Kafka, Redis, mock FIX)
- `make backtest STRATEGY=momentum_v3`
- OpenAPI/gRPC docs generated in CI
- Runbooks linked from Grafana dashboards

## Security

- OIDC for UI; service accounts for workloads
- SBOM + image scan on every build
- No production SSH; break-glass via SSM session manager
