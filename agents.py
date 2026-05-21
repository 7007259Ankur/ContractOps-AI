"""
agents.py — Agent 1 (IDP Parser) and Agent 2 (Auditor).

Each agent is a focused function with a single responsibility.
Context isolation is enforced: Agent 2 never sees the raw document.
"""

import json
import logging
from groq import Groq
from state import EnterpriseWorkflowState, ExtractedDocument, AuditResult
from tools import lookup_vendor_in_erp

logger = logging.getLogger(__name__)

MODEL = "llama-3.3-70b-versatile"


# ---------------------------------------------------------------------------
# AGENT 1: IDP PARSER
# ---------------------------------------------------------------------------

# JSON schema passed to Groq for structured extraction
DOCUMENT_SCHEMA = {
    "type": "object",
    "properties": {
        "vendor_name":     {"type": "string",  "description": "Name of the vendor or supplier"},
        "total_amount":    {"type": "number",  "description": "Total invoice or contract amount in USD"},
        "due_date":        {"type": "string",  "description": "Payment due date (ISO format preferred)"},
        "flagged_clauses": {
            "type": "array",
            "items": {"type": "string"},
            "description": "Any unusual, risky, or non-standard clauses found in the document"
        }
    },
    "required": ["vendor_name", "total_amount", "due_date", "flagged_clauses"]
}

IDP_TOOL_DEFINITION = {
    "type": "function",
    "function": {
        "name": "extract_document_data",
        "description": "Extract structured fields from an unstructured vendor invoice or contract.",
        "parameters": DOCUMENT_SCHEMA
    }
}


def run_idp_parser_agent(client: Groq, state: EnterpriseWorkflowState) -> None:
    """
    Agent 1: Parse raw document text into a structured ExtractedDocument.
    Uses Groq tool-calling to enforce the output schema.
    Mutates state.extracted_data in place.
    """
    logger.info("[AGENT 1] IDP Parser starting...")
    state.log("Agent 1 (IDP Parser): Extracting structured data from raw document.")

    messages = [
        {
            "role": "system",
            "content": (
                "You are a precise document intelligence parser for an enterprise contract management system. "
                "Extract all required fields from the provided document text. "
                "For flagged_clauses, identify any unusual payment terms, liability waivers, auto-renewal clauses, "
                "or non-standard conditions. If none exist, return an empty list."
            )
        },
        {
            "role": "user",
            "content": f"Parse the following document:\n\n{state.raw_document}"
        }
    ]

    response = client.chat.completions.create(
        model=MODEL,
        messages=messages,
        tools=[IDP_TOOL_DEFINITION],
        tool_choice={"type": "function", "function": {"name": "extract_document_data"}}
    )

    tool_call = response.choices[0].message.tool_calls[0]
    raw_args = json.loads(tool_call.function.arguments)

    state.extracted_data = ExtractedDocument(**raw_args)
    state.log(f"Agent 1 result: vendor='{state.extracted_data.vendor_name}', "
              f"amount=${state.extracted_data.total_amount:,.2f}, "
              f"due={state.extracted_data.due_date}, "
              f"flagged_clauses={state.extracted_data.flagged_clauses}")
    logger.info(f"[AGENT 1] Extraction complete: {state.extracted_data.model_dump()}")


# ---------------------------------------------------------------------------
# AGENT 2: AUDITOR (with Tool Use)
# ---------------------------------------------------------------------------

AUDITOR_TOOL_DEFINITION = {
    "type": "function",
    "function": {
        "name": "lookup_vendor_in_erp",
        "description": "Look up a vendor by name in the enterprise ERP system to verify their compliance status.",
        "parameters": {
            "type": "object",
            "properties": {
                "vendor_name": {
                    "type": "string",
                    "description": "The exact vendor name to look up."
                }
            },
            "required": ["vendor_name"]
        }
    }
}


def run_auditor_agent(client: Groq, state: EnterpriseWorkflowState) -> None:
    """
    Agent 2: Verify vendor compliance via ERP tool call.
    Only receives vendor_name — never the full document (context isolation).
    Mutates state.audit_result in place.
    """
    if not state.extracted_data:
        raise ValueError("Auditor Agent requires extracted_data from Agent 1.")

    vendor_name = state.extracted_data.vendor_name
    logger.info(f"[AGENT 2] Auditor starting for vendor: '{vendor_name}'")
    state.log(f"Agent 2 (Auditor): Verifying vendor '{vendor_name}' in ERP.")

    messages = [
        {
            "role": "system",
            "content": (
                "You are a compliance auditor agent. Your only job is to verify vendor status "
                "using the ERP lookup tool. Always call the tool before drawing any conclusions."
            )
        },
        {
            "role": "user",
            "content": f"Please verify the compliance status of vendor: '{vendor_name}'"
        }
    ]

    # First LLM call — model decides to call the tool
    response = client.chat.completions.create(
        model=MODEL,
        messages=messages,
        tools=[AUDITOR_TOOL_DEFINITION],
        tool_choice={"type": "function", "function": {"name": "lookup_vendor_in_erp"}}
    )

    tool_call = response.choices[0].message.tool_calls[0]
    tool_args = json.loads(tool_call.function.arguments)

    # Execute the local tool
    erp_result = lookup_vendor_in_erp(tool_args["vendor_name"])

    # Feed tool result back to the model for final analysis
    messages.append(response.choices[0].message)
    messages.append({
        "role": "tool",
        "tool_call_id": tool_call.id,
        "content": json.dumps(erp_result)
    })

    final_response = client.chat.completions.create(
        model=MODEL,
        messages=messages,
        tools=[AUDITOR_TOOL_DEFINITION]
    )

    analysis = final_response.choices[0].message.content or ""

    state.audit_result = AuditResult(
        vendor_name=erp_result["vendor_name"],
        erp_status=erp_result["status"],
        risk_score=erp_result.get("risk_score"),
        notes=analysis.strip()
    )

    state.log(f"Agent 2 result: status={state.audit_result.erp_status}, "
              f"risk_score={state.audit_result.risk_score}")
    logger.info(f"[AGENT 2] Audit complete: {state.audit_result.model_dump()}")
