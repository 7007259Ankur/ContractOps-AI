"""
orchestrator.py — Central pipeline coordinator and deterministic routing layer.

The orchestrator owns the business rules. AI agents handle intelligence;
the orchestrator handles decisions. This separation is what makes enterprise
workflows reliable and auditable.
"""

import logging
import os
from groq import Groq
from dotenv import load_dotenv

from state import EnterpriseWorkflowState
from agents import run_idp_parser_agent, run_auditor_agent

load_dotenv()
logger = logging.getLogger(__name__)

# ANSI color codes for terminal output
GREEN  = "\033[92m"
RED    = "\033[91m"
YELLOW = "\033[93m"
CYAN   = "\033[96m"
BOLD   = "\033[1m"
RESET  = "\033[0m"

HIGH_RISK_AMOUNT_THRESHOLD = 10_000.00


# ---------------------------------------------------------------------------
# DELIVERY TRIGGERS
# ---------------------------------------------------------------------------

def trigger_approved_webhook(state: EnterpriseWorkflowState) -> None:
    """Mock webhook delivery to the accounting system for approved contracts."""
    doc = state.extracted_data
    payload = {
        "event":       "CONTRACT_APPROVED",
        "vendor":      doc.vendor_name,
        "amount":      doc.total_amount,
        "due_date":    doc.due_date,
        "destination": "accounting-system.internal/api/invoices/ingest"
    }
    print(f"\n{GREEN}{BOLD}{'='*60}")
    print("  ✅  WEBHOOK → ACCOUNTING SYSTEM")
    print(f"{'='*60}{RESET}")
    print(f"{GREEN}  Endpoint : {payload['destination']}")
    print(f"  Vendor   : {payload['vendor']}")
    print(f"  Amount   : ${payload['amount']:,.2f}")
    print(f"  Due Date : {payload['due_date']}")
    print(f"  Status   : {payload['event']}{RESET}")
    print(f"{GREEN}{BOLD}{'='*60}{RESET}\n")


def trigger_high_risk_slack_alert(state: EnterpriseWorkflowState) -> None:
    """Mock Slack alert to the compliance leadership channel for high-risk contracts."""
    doc   = state.extracted_data
    audit = state.audit_result
    reasons = [r for r in state.routing_logs if "RULE" in r]

    print(f"\n{RED}{BOLD}{'!'*60}")
    print("  🚨  SLACK ALERT → #compliance-leadership")
    print(f"{'!'*60}{RESET}")
    print(f"{RED}  Vendor      : {doc.vendor_name}")
    print(f"  Amount      : ${doc.total_amount:,.2f}")
    print(f"  ERP Status  : {audit.erp_status}")
    print(f"  Risk Score  : {audit.risk_score or 'N/A'}")
    if doc.flagged_clauses:
        print(f"  ⚠ Flagged Clauses:")
        for clause in doc.flagged_clauses:
            print(f"      - {clause}")
    print(f"  Trigger(s)  :")
    for reason in reasons:
        print(f"      • {reason}")
    print(f"  Action      : MANUAL REVIEW REQUIRED — do not process automatically.{RESET}")
    print(f"{RED}{BOLD}{'!'*60}{RESET}\n")


# ---------------------------------------------------------------------------
# ORCHESTRATOR
# ---------------------------------------------------------------------------

def run_contract_pipeline(raw_doc_text: str) -> EnterpriseWorkflowState:
    """
    Main pipeline entry point.

    Flow:
      1. Agent 1 (IDP Parser)  → extract structured data
      2. Agent 2 (Auditor)     → verify vendor via ERP tool
      3. Deterministic routing → apply business rules
      4. Delivery trigger      → webhook or Slack alert
    """
    api_key = os.getenv("GROQ_API_KEY")
    if not api_key:
        raise EnvironmentError("GROQ_API_KEY not set. Copy .env.example to .env and add your key.")

    client = Groq(api_key=api_key)
    state  = EnterpriseWorkflowState(raw_document=raw_doc_text)

    # ── Step 1: IDP Parser ──────────────────────────────────────────────────
    run_idp_parser_agent(client, state)

    # ── Step 2: Auditor ─────────────────────────────────────────────────────
    run_auditor_agent(client, state)

    # ── Step 3: Deterministic Business Rules ────────────────────────────────
    erp_status    = state.audit_result.erp_status
    total_amount  = state.extracted_data.total_amount
    is_high_risk  = False

    if erp_status == "BLACKLISTED":
        state.log(f"RULE TRIGGERED: Vendor is BLACKLISTED in ERP.")
        is_high_risk = True

    if total_amount > HIGH_RISK_AMOUNT_THRESHOLD:
        state.log(f"RULE TRIGGERED: Amount ${total_amount:,.2f} exceeds threshold ${HIGH_RISK_AMOUNT_THRESHOLD:,.2f}.")
        is_high_risk = True

    if erp_status == "UNVERIFIED":
        state.log("RULE TRIGGERED: Vendor is UNVERIFIED — not present in ERP.")
        is_high_risk = True

    state.routing_decision = "HIGH_RISK" if is_high_risk else "APPROVED"
    state.log(f"Final routing decision: {state.routing_decision}")
    logger.info(f"[ORCHESTRATOR] Routing decision: {state.routing_decision}")

    # ── Step 4: Delivery Trigger ─────────────────────────────────────────────
    if state.routing_decision == "APPROVED":
        trigger_approved_webhook(state)
    else:
        trigger_high_risk_slack_alert(state)

    return state
