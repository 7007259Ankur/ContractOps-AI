"""
state.py — Shared workflow state passed between all agents.
Pydantic ensures type safety and clean serialization at every step.
"""

from typing import Optional
from pydantic import BaseModel, Field


class ExtractedDocument(BaseModel):
    """Structured output from the IDP Parser Agent."""
    vendor_name: str
    total_amount: float
    due_date: str
    flagged_clauses: list[str] = Field(default_factory=list)


class AuditResult(BaseModel):
    """Result from the Auditor Agent after ERP lookup."""
    vendor_name: str
    erp_status: str          # APPROVED | PENDING_REVIEW | BLACKLISTED | UNVERIFIED
    risk_score: Optional[str] = None
    notes: str = ""


class EnterpriseWorkflowState(BaseModel):
    """
    Central state object threaded through the entire pipeline.
    Each agent reads from and writes to this object — nothing else is shared.
    """
    raw_document: str
    extracted_data: Optional[ExtractedDocument] = None
    audit_result: Optional[AuditResult] = None
    routing_decision: Optional[str] = None   # HIGH_RISK | APPROVED
    routing_logs: list[str] = Field(default_factory=list)

    def log(self, message: str) -> None:
        """Append a routing/audit log entry."""
        self.routing_logs.append(message)
