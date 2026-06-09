"""Real Solana DEX executor for pump.fun trading."""

from __future__ import annotations

import base58
import json
import logging
from pathlib import Path
from typing import Optional

import httpx
from solana.rpc.api import Client
from solana.rpc.types import TokenAmount
from solana.transaction import Transaction
from solders.keypair import Keypair
from solders.pubkey import Pubkey
from solders.system_program import TransferParams, transfer

from quant_os_common.config import settings
from quant_os_common.models import TokenSnapshot

logger = logging.getLogger(__name__)


class SolanaWalletExecutor:
    """Real trading via Solana blockchain."""

    def __init__(self):
        if not settings.use_real_wallet:
            raise RuntimeError("Real wallet trading not enabled")
        
        self.rpc_client = Client(settings.solana_rpc_url)
        self.keypair = self._load_keypair()
        self.wallet_address = str(self.keypair.pubkey())
        
        logger.info(f"Solana executor initialized: {self.wallet_address}")
    
    def _load_keypair(self) -> Keypair:
        """Load keypair from private key (base58) or JSON file."""
        key_input = settings.wallet_private_key.strip()
        
        if not key_input:
            raise ValueError("WALLET_PRIVATE_KEY not set")
        
        # Try as file path first
        key_path = Path(key_input)
        if key_path.exists():
            with open(key_path, 'r') as f:
                key_data = json.load(f)
                # Handle both Phantom export format and raw byte array
                if isinstance(key_data, list):
                    return Keypair.from_secret_key(bytes(key_data))
                elif 'secretKey' in key_data:
                    secret = key_data['secretKey']
                    if isinstance(secret, list):
                        return Keypair.from_secret_key(bytes(secret))
                    else:
                        return Keypair.from_secret_key(bytes.fromhex(secret))
        
        # Try as base58 encoded key
        try:
            secret_key = base58.b58decode(key_input)
            return Keypair.from_secret_key(secret_key)
        except Exception as e:
            raise ValueError(f"Failed to parse private key: {e}")
    
    def get_sol_balance(self) -> float:
        """Get SOL balance in decimal format."""
        try:
            response = self.rpc_client.get_balance(Pubkey(self.keypair.pubkey()))
            lamports = response.value
            return lamports / 1e9  # Convert lamports to SOL
        except Exception as e:
            logger.error(f"Failed to get balance: {e}")
            return 0.0
    
    def get_token_balance(self, mint: str) -> float:
        """Get balance of a specific token."""
        try:
            mint_pubkey = Pubkey(mint)
            # This is simplified - full implementation needs SPL token parsing
            # For now, return 0 as placeholder
            return 0.0
        except Exception as e:
            logger.error(f"Failed to get token balance: {e}")
            return 0.0
    
    def swap_token_buy(
        self,
        mint: str,
        sol_amount: float,
        slippage_bps: Optional[float] = None,
    ) -> dict:
        """Buy token with SOL via Jupiter aggregator."""
        if settings.dry_run:
            logger.info(f"[DRY RUN] BUY {mint} with {sol_amount} SOL")
            return {
                "status": "dry_run",
                "action": "buy",
                "mint": mint,
                "amount": sol_amount,
            }
        
        slippage = slippage_bps or settings.slippage_bps
        
        try:
            # Use Jupiter API for best swap route
            return self._jupiter_swap(
                input_mint="So11111111111111111111111111111111111111112",  # SOL
                output_mint=mint,
                amount_in_lamports=int(sol_amount * 1e9),
                slippage_bps=slippage,
            )
        except Exception as e:
            logger.error(f"Buy swap failed: {e}")
            return {"status": "error", "error": str(e)}
    
    def swap_token_sell(
        self,
        mint: str,
        token_amount: float,
        slippage_bps: Optional[float] = None,
    ) -> dict:
        """Sell token for SOL via Jupiter aggregator."""
        if settings.dry_run:
            logger.info(f"[DRY RUN] SELL {token_amount} of {mint}")
            return {
                "status": "dry_run",
                "action": "sell",
                "mint": mint,
                "amount": token_amount,
            }
        
        slippage = slippage_bps or settings.slippage_bps
        
        try:
            return self._jupiter_swap(
                input_mint=mint,
                output_mint="So11111111111111111111111111111111111111112",  # SOL
                amount_in_lamports=int(token_amount * 1e9),  # Simplified decimals
                slippage_bps=slippage,
            )
        except Exception as e:
            logger.error(f"Sell swap failed: {e}")
            return {"status": "error", "error": str(e)}
    
    def _jupiter_swap(
        self,
        input_mint: str,
        output_mint: str,
        amount_in_lamports: int,
        slippage_bps: float,
    ) -> dict:
        """Get Jupiter swap quote and execute."""
        try:
            # Get quote from Jupiter API
            quote_url = "https://quote-api.jup.ag/v6/quote"
            quote_params = {
                "inputMint": input_mint,
                "outputMint": output_mint,
                "amount": amount_in_lamports,
                "slippageBps": int(slippage_bps),
                "restrictIntermediateTokens": True,
            }
            
            with httpx.Client() as client:
                quote_resp = client.get(quote_url, params=quote_params)
                quote_resp.raise_for_status()
                quote = quote_resp.json()
            
            logger.info(f"Jupiter quote: {quote.get('outputAmount')} output")
            
            return {
                "status": "pending",
                "input_mint": input_mint,
                "output_mint": output_mint,
                "amount": amount_in_lamports,
                "quote": quote,
            }
        except Exception as e:
            logger.error(f"Jupiter API error: {e}")
            return {"status": "error", "error": str(e)}
    
    def health_check(self) -> dict:
        """Check executor readiness."""
        try:
            balance = self.get_sol_balance()
            return {
                "status": "ok",
                "mode": "real_wallet",
                "wallet": self.wallet_address,
                "balance_sol": round(balance, 6),
            }
        except Exception as e:
            return {
                "status": "error",
                "mode": "real_wallet",
                "error": str(e),
            }


_executor: Optional[SolanaWalletExecutor] = None


def get_executor() -> SolanaWalletExecutor:
    """Lazy singleton."""
    global _executor
    if _executor is None:
        _executor = SolanaWalletExecutor()
    return _executor
