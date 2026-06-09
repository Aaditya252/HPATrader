# Real Wallet Trading — Quick Start 🚀

## 1️⃣ Get Your Private Key

### Phantom Wallet (Easiest)

1. Open **Phantom** → Click your account
2. **Settings** → **Developer** → **Show Private Key**
3. Copy the key (it's Base58 encoded)
4. ⚠️ **NEVER SHARE THIS KEY**

### Solana CLI (Alternative)

```powershell
solana-keygen new -o my-keypair.json
solana-keygen pubkey my-keypair.json
```

---

## 2️⃣ Fund Your Wallet

Send ~0.5 SOL to your wallet address:

- Via Phantom transfer from another wallet
- Via exchange (FTX, Binance, Kraken)
- Via Solana airdrop (if eligible)

**Check balance:**

```
https://solscan.io/account/YOUR_ADDRESS
```

---

## 3️⃣ Update .env File

Edit `.env` in project root:

```env
# ENABLE REAL WALLET
USE_REAL_WALLET=true
AUTO_TRADE_ENABLED=true

# TEST FIRST (logs trades, doesn't execute)
DRY_RUN=true

# Your private key
WALLET_PRIVATE_KEY=YourBase58PrivateKeyHere

# Or path to JSON:
# WALLET_PRIVATE_KEY=/path/to/my-keypair.json

# Start small!
MAX_PER_TRADE_SOL=0.05
SLIPPAGE_BPS=500

# RPC (free tier OK for testing)
SOLANA_RPC_URL=https://api.mainnet-beta.solana.com
```

---

## 4️⃣ Install Dependencies

```powershell
# Activate venv
. .\.venv\Scripts\Activate.ps1

# Install with real wallet support
pip install -e ".[dev]" -U
```

---

## 5️⃣ Test with DRY_RUN=true

```powershell
# Keep DRY_RUN=true in .env

# Start the engines
.\scripts\run_app.ps1

# Look for log output like:
# [DRY RUN] BUY 6x1xL9i3GhRH3BNtXjTKGa4RMx3jjnhMEAQVfZoVLmZU with 0.05 SOL
```

**Wait for 5-10 dry runs before going live!**

---

## 6️⃣ Go Live

Only after successful dry runs:

```env
DRY_RUN=false    # ⚠️ REAL TRADES NOW!
```

Then run again:

```powershell
.\scripts\run_app.ps1
```

Monitor at: **http://127.0.0.1:8080/**

---

## 7️⃣ Watch Your Trades

### Dashboard

- Real-time portfolio value
- Active positions
- Recent fills (with Solscan links)

### Verify on Solscan

Each trade creates a transaction:

```
https://solscan.io/tx/TRANSACTION_SIGNATURE
```

---

## ⚡ Safety Tips

✅ **DO:**

- Test with DRY_RUN=true first
- Use a fresh wallet (not main holdings)
- Start with MAX_PER_TRADE_SOL=0.01
- Use paid RPC for production
- Monitor dashboard actively
- Set daily loss limit

❌ **DON'T:**

- Commit .env to git
- Use your main wallet
- Skip dry run testing
- Use free RPC for large trades
- Leave unattended for hours
- Trade with rent money

---

## Troubleshooting

### Private key error?

```
Error: Failed to parse private key
```

- Verify key is Base58 (Phantom export)
- Try JSON file path instead
- Export key from Phantom again

### Swap failed?

- Check SOL balance
- Try higher slippage: `SLIPPAGE_BPS=1000`
- Use paid RPC

### No trades triggering?

- Check DexScreener feed is running
- Verify token is on Solana mainnet
- Check PRS scores in dashboard

---

## Links

- **Dashboard:** http://127.0.0.1:8080/
- **Solscan Explorer:** https://solscan.io/
- **Pump.fun:** https://pump.fun/
- **Setup Guide:** See `WALLET_SETUP.md`

---

Good luck! 🎯
