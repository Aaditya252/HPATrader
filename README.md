# Quantitative Trading OS

**Real-time alpha · Risk-aware execution · Live memecoin radar · Paper trading**

## All phases implemented

| Phase | Feature |
|-------|---------|
| 1–3 | PRS engine, Redis, Kafka |
| 4 | DexScreener live Solana data |
| 5 | ML calibrated P(pump) + Tier-1 gate |
| 6 | Pre-trade Kelly + paper DEX auto-execution |
| 7 | React Pump Radar dashboard |

## Quick start

```powershell
cd "d:\AutoTrading High end class OS"
.\scripts\run_dev.ps1
```

Open **http://127.0.0.1:8080/** (build UI first with `.\scripts\build_ui.ps1` if needed).

- **Portfolio:** http://127.0.0.1:8080/portfolio  
- **Health:** http://127.0.0.1:8080/health  
- **Resume guide:** [PROGRESS.md](PROGRESS.md)

## Architecture

See [docs/architecture/ARCHITECTURE.md](docs/architecture/ARCHITECTURE.md)
