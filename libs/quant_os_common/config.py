from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    use_redis: bool = False
    use_kafka: bool = False
    redis_url: str = "redis://localhost:6379/0"
    kafka_bootstrap: str = "localhost:19092"

    # Feed: mock | dexscreener | both
    feed_mode: str = "dexscreener"
    dexscreener_base_url: str = "https://api.dexscreener.com"
    dexscreener_chain: str = "solana"
    dexscreener_poll_sec: float = 15.0
    dexscreener_discover_sec: float = 60.0
    dexscreener_max_tokens: int = 25

    tier1_pump_threshold: float = 0.99
    tier1_prs_min: float = 85.0
    tier2_prs_min: float = 65.0

    pump_readiness_url: str = "http://127.0.0.1:8001"
    timing_engine_url: str = "http://127.0.0.1:8002"
    token_safety_url: str = "http://127.0.0.1:8003"
    mock_feed_url: str = "http://127.0.0.1:8004"
    chain_ingest_url: str = "http://127.0.0.1:8006"
    ml_inference_url: str = "http://127.0.0.1:8007"
    dex_executor_url: str = "http://127.0.0.1:8008"
    pre_trade_url: str = "http://127.0.0.1:8005"

    auto_trade_enabled: bool = True
    paper_starting_usd: float = 10_000.0
    meme_book_max_pct: float = 0.15
    daily_loss_limit_pct: float = 0.05

    # Real wallet trading
    use_real_wallet: bool = False
    solana_rpc_url: str = "https://api.mainnet-beta.solana.com"
    wallet_private_key: str = ""  # Base58 encoded or path to JSON keypair
    wallet_address: str = ""
    pump_fun_program_id: str = "6EF8rrecthR5Dkz92Emixx7Q8MJ2gMgk8TViYiRCn5w"
    slippage_bps: float = 500.0  # 5% default slippage
    max_per_trade_sol: float = 0.1  # Max 0.1 SOL per trade
    dry_run: bool = False  # If true, log trades but don't execute


settings = Settings()
