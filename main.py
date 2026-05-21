"""
main.py — ContractOps AI entry point.

Three test cases that exercise every routing branch:
  Test 1 → APPROVED  (ACME Corp, $4,500 — clean path)
  Test 2 → HIGH_RISK (Initech LLC, $75,000 — amount threshold)
  Test 3 → HIGH_RISK (Cyberdyne Systems, $2,000 — blacklisted vendor)
"""

import logging
import sys
from orchestrator import run_contract_pipeline

# ---------------------------------------------------------------------------
# Logging configuration
# ---------------------------------------------------------------------------
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s  %(levelname)-8s  %(name)s — %(message)s",
    datefmt="%H:%M:%S",
    handlers=[logging.StreamHandler(sys.stdout)]
)
logger = logging.getLogger(__name__)

CYAN  = "\033[96m"
BOLD  = "\033[1m"
RESET = "\033[0m"

# ---------------------------------------------------------------------------
# Test documents
# ---------------------------------------------------------------------------

TEST_CASES = [
    {
        "label": "Test 1 — ACME Corp | $4,500 | Expected: APPROVED",
        "document": """
            VENDOR INVOICE
            Vendor: ACME Corp
            Invoice #: INV-2024-0042
            Date Issued: 2024-06-01
            Payment Due: 2024-07-01
            Services Rendered: Cloud infrastructure consulting and setup for Q2 2024.
            Total Amount Due: $4,500.00
            Payment Terms: Net 30. Standard terms apply.
        """
    },
    {
        "label": "Test 2 — Initech LLC | $75,000 | Expected: HIGH_RISK (amount)",
        "document": """
            MASTER SERVICE AGREEMENT
            Vendor: Initech LLC
            Contract #: MSA-2024-0099
            Effective Date: 2024-06-15
            Payment Due: 2024-09-15
            Scope: Enterprise software licensing and 12-month support retainer.
            Total Contract Value: $75,000.00
            Special Clauses:
              - Auto-renewal clause: Contract renews automatically unless cancelled 90 days prior.
              - Liability cap waived for data breaches caused by vendor negligence.
        """
    },
    {
        "label": "Test 3 — Cyberdyne Systems | $2,000 | Expected: HIGH_RISK (blacklisted)",
        "document": """
            INVOICE
            Vendor: Cyberdyne Systems
            Invoice #: CYB-2024-007
            Date Issued: 2024-06-20
            Payment Due: 2024-07-20
            Description: Robotics hardware components — batch order #7.
            Total Amount Due: $2,000.00
            Payment Terms: Net 30.
        """
    }
]


def print_separator(label: str) -> None:
    print(f"\n{CYAN}{BOLD}{'─'*60}")
    print(f"  {label}")
    print(f"{'─'*60}{RESET}\n")


def print_audit_trail(state) -> None:
    """Print the full routing log for transparency."""
    print(f"\n  📋  Audit Trail:")
    for entry in state.routing_logs:
        print(f"      › {entry}")
    print()


# ---------------------------------------------------------------------------
# Main
# ---------------------------------------------------------------------------

if __name__ == "__main__":
    for i, test in enumerate(TEST_CASES, start=1):
        print_separator(test["label"])
        try:
            state = run_contract_pipeline(test["document"])
            print_audit_trail(state)
        except Exception as e:
            logger.error(f"Pipeline failed for test {i}: {e}", exc_info=True)
