"""
tools.py — Local tool implementations callable by agents.
Simulates enterprise ERP integration via a local JSON database.
"""

import json
import logging
from pathlib import Path

logger = logging.getLogger(__name__)

ERP_DB_PATH = Path(__file__).parent / "mock_erp.json"


def lookup_vendor_in_erp(vendor_name: str) -> dict:
    """
    Tool: Look up a vendor in the mock ERP system.

    Args:
        vendor_name: The vendor name to search for (case-insensitive).

    Returns:
        A dict with vendor_name, status, and risk_score.
        If not found, returns UNVERIFIED status.
    """
    logger.info(f"[TOOL] ERP lookup for vendor: '{vendor_name}'")

    try:
        with open(ERP_DB_PATH, "r") as f:
            vendors: list[dict] = json.load(f)
    except FileNotFoundError:
        logger.error(f"ERP database not found at {ERP_DB_PATH}")
        return {"vendor_name": vendor_name, "status": "UNVERIFIED", "risk_score": None}

    # Case-insensitive match
    for vendor in vendors:
        if vendor["vendor_name"].lower() == vendor_name.lower():
            logger.info(f"[TOOL] Found vendor: {vendor}")
            return vendor

    logger.warning(f"[TOOL] Vendor '{vendor_name}' not found in ERP — flagging as UNVERIFIED")
    return {"vendor_name": vendor_name, "status": "UNVERIFIED", "risk_score": None}
