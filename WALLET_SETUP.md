# Real Wallet Trading Setup — Pump.fun 🚀

This guide walks you through enabling real wallet trading with the Quant Trading OS.

## ⚠️ SAFETY FIRST

1. **Test with DRY_RUN=true** — Logs trades without executing
2. **Use a fresh wallet** — Not your main holdings wallet
3. **Start with small amounts** — MAX_PER_TRADE_SOL=0.01 (~$1.50)
4. **Use paid/private RPC** — Reduces MEV risk and slippage

---

## Step 1: Create a Dedicated Trading Wallet

### Option A: Using Phantom Wallet (GUI)

1. Open Phantom → Create new wallet
2. Fund with ~0.5-1 SOL for testing
3. Settings → Developer → Export Private Key
4. Copy the Base58 key

### Option B: Using Solana CLI (Command Line)

```powershell
# Install Solana CLI (if not already installed)
winget install Solana.Solana

# Create new keypair
solana-keygen new -o trading-keypair.json

# Check address
solana-keygen pubkey trading-keypair.json

# Fund the wallet via Phantom or airdrop
```

---

## Step 2: Configure .env File

Open `.env` in the project root and fill in:

```env
USE_REAL_WALLET=true
AUTO_TRADE_ENABLED=true
DRY_RUN=true        # KEEP TRUE FOR TESTING!

# Your private key (KEEP SECRET!)
WALLET_PRIVATE_KEY=YourBase58PrivateKeyHere

# Or path to JSON keypair:
# WALLET_PRIVATE_KEY=/path/to/trading-keypair.json

# Use a better RPC for production
SOLANA_RPC_URL=https://api.mainnet-beta.solana.com
# Or upgrade to paid: Alchemy, Helius, Magic Eden

# Risk controls
MAX_PER_TRADE_SOL=0.05    # Start small!
SLIPPAGE_BPS=500          # 5% slippage tolerance
```

---

## Step 3: Test with DRY_RUN=true

```powershell
# Keep DRY_RUN=true in .env
DRY_RUN=true

# Run the engines
.\scripts\run_app.ps1

# Monitor the terminal output
# Look for log messages like:
# [DRY RUN] BUY 6x1xL9i3GhRH3BNtXjTKGa4RMx3jjnhMEAQVfZoVLmZU with 0.05 SOL
```

**Wait for 10+ dry runs** before going live. Verify:

- ✅ Signals are detected
- ✅ Timing is correct
- ✅ Trade sizes are reasonable
- ✅ No errors in logs

---

## Step 4: Go Live (Real Trading)

Only after 20+ successful dry runs:

```env
DRY_RUN=false        # ⚠️ REAL TRADES NOW!
MAX_PER_TRADE_SOL=0.05
```

Monitor in real-time:

- Open http://127.0.0.1:8080/ in browser
- Watch the portfolio in top-right
- Check recent fills in the table

---

## Step 5: Risk Management

### Per-Trade Limits

```env
MAX_PER_TRADE_SOL=0.05       # ~$0.75 each trade
SLIPPAGE_BPS=500             # 5% max slippage
```

### Daily Limits (via pre-trade)

```env
DAILY_LOSS_LIMIT_PCT=0.05    # Stop after 5% loss
MEME_BOOK_MAX_PCT=0.15       # Max 15% of wallet in memes
```

### Auto-Exit Signals

- Tier-1 pump confirmed → auto-enter
- Price rises 20% → auto-sell 33%
- Price falls 15% → exit all
- Daily loss limit hit → stop trading

---

## Advanced: Private RPC

For production, use a **paid private RPC** to avoid MEV:

### Alchemy (Recommended)

```env
SOLANA_RPC_URL=https://solana-mainnet.g.alchemy.com/v2/YOUR_API_KEY
```

### Helius

```env
SOLANA_RPC_URL=https://api.helius.xyz/?api-key=YOUR_API_KEY
```

### Magic Eden

```env
SOLANA_RPC_URL=https://api.mainnet-beta.solana.com
```

---

## Troubleshooting

### "Failed to parse private key"

- Check Base58 encoding
- Try JSON file path instead
- Export key from Phantom again

### "Insufficient SOL balance"

- Fund the wallet with more SOL
- Check it on Solscan: https://solscan.io/account/YOUR_ADDRESS

### "Swap failed"

- Check RPC is responding: `SOLANA_RPC_URL`
- Increase `SLIPPAGE_BPS` to 1000 (10%)
- Try a paid RPC instead of free tier

### "Token not found on pump.fun"

- Wait for token to propagate
- Check DexScreener feed is running
- Verify token is Solana mainnet

---

## Monitoring

### Real-time Dashboard

```
http://127.0.0.1:8080/
```

- Portfolio equity & cash
- Active positions
- Recent fills
- PRS scores & signals

### Wallet Balance

Check on Solscan: https://solscan.io/

### Txn Verification

Each trade creates a Solana transaction. Verify:

```
https://solscan.io/tx/YOUR_TRANSACTION_SIGNATURE
```

---

## Emergency Stop

**Press Ctrl+C** in terminal to immediately stop:

- New trade generation
- All background services
- Graceful shutdown

Existing trades are on-chain (irreversible).

---

## Security Checklist

- [ ] Private key stored safely (not in git)
- [ ] .env file in .gitignore
- [ ] Tested with DRY_RUN=true
- [ ] Fresh wallet with limited funds
- [ ] Monitoring dashboard active
- [ ] Slippage tolerance set reasonable
- [ ] Daily loss limit configured

---

## FAQ

**Q: Will this make me rich?**  
A: No. This is a **research project**. Meme trading is high-risk. Only use funds you can afford to lose.

**Q: Can I pause/resume trading?**  
A: Set `AUTO_TRADE_ENABLED=false` to pause. Trades restart when set to `true`.

**Q: How do I withdraw profits?**  
A: Use Phantom wallet to transfer SOL out to your main wallet.

**Q: What if a trade fails?**  
A: Logs are in terminal. Check RPC, slippage, and wallet balance.

---

## Next Steps

1. ✅ Get private key
2. ✅ Set `.env` with `DRY_RUN=true`
3. ✅ Run `.\scripts\run_app.ps1`
4. ✅ Monitor 10+ dry runs
5. ✅ Set `DRY_RUN=false`
6. ✅ Watch portfolio grow (or shrink 😅)

Good luck! 🚀
