"""Domain models — Avro-compatible shapes for later Kafka."""

from __future__ import annotations

from enum import Enum
from typing import Any

from pydantic import BaseModel, Field


class PumpPhase(str, Enum):
    DORMANT = "DORMANT"
    ACCUMULATION = "ACCUMULATION"
    PRE_PUMP = "PRE_PUMP"
    IGNITION = "IGNITION"
    BLOW_OFF = "BLOW_OFF"
    DECAY = "DECAY"


class TimingPhase(str, Enum):
    FLAT = "FLAT"
    WATCH = "WATCH"
    ARMED = "ARMED"
    LONG = "LONG"
    SCALE = "SCALE"
    EXIT_PARTIAL = "EXIT_PARTIAL"


class ChainTrade(BaseModel):
    instrument_id: str
    side: str  # buy | sell
    size_usd: float
    price: float
    ts: float


class PoolSnapshot(BaseModel):
    instrument_id: str
    liquidity_usd: float
    price: float = 0.0
    buy_ratio_5m: float = 0.5
    volume_z_5m: float = 0.0
    spread_bps: float = 50.0
    ts: float


class SocialVelocity(BaseModel):
    instrument_id: str
    mention_slope_5m: float = 0.0
    mention_slope_1h: float = 0.0
    influencer_score: float = 0.0
    ts: float


class SafetyReport(BaseModel):
    instrument_id: str
    honeypot: bool = False
    sell_tax_pct: float = 0.0
    top10_holder_pct: float = 50.0
    lp_locked_pct: float = 0.0
    dev_sold: bool = False
    rug_score: float = 0.0  # 0 safe, 1 rug
    pass_safety: bool = True
    ts: float


class TokenSnapshot(BaseModel):
    """All inputs needed for PRS."""

    instrument_id: str
    symbol: str = ""
    pool: PoolSnapshot
    social: SocialVelocity | None = None
    safety: SafetyReport | None = None
    smart_money_net_usd_15m: float = 0.0
    holder_growth_1h_pct: float = 0.0
    p_pump_calibrated: float | None = None
    ts: float


class PRSResult(BaseModel):
    instrument_id: str
    prs: float = Field(ge=0, le=100)
    phase: PumpPhase
    subscores: dict[str, float] = Field(default_factory=dict)
    p_pump: float = Field(ge=0, le=1)
    tier: str = "T0"  # T0 watch, T1 conviction, T2 probe
    safety_pass: bool = True
    ts: float


class TimingState(BaseModel):
    instrument_id: str
    phase: TimingPhase = TimingPhase.FLAT
    enter_long: bool = False
    exit_all: bool = False
    exit_partial: bool = False
    stop_price: float | None = None
    fired_rules: list[str] = Field(default_factory=list)
    ts: float
    meta: dict[str, Any] = Field(default_factory=dict)


class RadarRow(BaseModel):
    """Pump Radar row for UI."""

    instrument_id: str
    symbol: str
    prs: float
    phase: PumpPhase
    p_pump: float
    tier: str
    timing_phase: TimingPhase
    enter_long: bool
    safety_pass: bool
    liquidity_usd: float
