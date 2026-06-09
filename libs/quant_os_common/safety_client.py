"""Token safety scan via internal service."""

from __future__ import annotations

import logging

import httpx

from quant_os_common.config import settings
from quant_os_common.models import SafetyReport, TokenSnapshot

logger = logging.getLogger(__name__)


async def attach_safety(snap: TokenSnapshot) -> TokenSnapshot:
    try:
        async with httpx.AsyncClient(timeout=3.0) as client:
            r = await client.post(f"{settings.token_safety_url}/scan", json=snap.model_dump(mode="json"))
            if r.status_code == 200:
                snap.safety = SafetyReport.model_validate(r.json())
    except Exception as e:
        logger.debug("safety scan skipped for %s: %s", snap.instrument_id, e)
    return snap
