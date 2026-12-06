"""Typed domain records used by the synthetic sourcing workflow."""
from __future__ import annotations

from dataclasses import asdict, dataclass, field
from decimal import Decimal
from typing import Any


class ConsentError(RuntimeError):
    """Raised when a mock financial-data tool is called without permission."""


@dataclass(frozen=True)
class BorrowerProfile:
    borrower_id: str
    scenario_truth: str  # Synthetic evaluation label; agents must never use this field.
    city: str
    tier: str
    state: str
    preferred_language: str
    source: str
    dsa_id: str
    public_intent_score: float
    sector_demand_score: float
    monthly_inflow_inr: Decimal
    monthly_outflow_inr: Decimal
    debt_service_inr: Decimal
    average_balance_inr: Decimal
    cashflow_volatility: float
    vintage_months: int
    bureau_score: int
    recent_dpd_30: int
    aa_consent: bool
    aa_consent_token: str
    gst_consent: bool
    gst_consent_token: str
    bureau_consent: bool
    marketing_consent: bool
    dnd_registered: bool
    statement_opening_inr: Decimal
    statement_credits_inr: Decimal
    statement_debits_inr: Decimal
    statement_reported_closing_inr: Decimal
    gst_related_party_ratio: float
    nach_bounces_6m: int
    pan_aadhaar_name_similarity: float
    multi_lender_submission: bool
    duplicate_lead: bool
    documents_present: bool
    user_reply: str

    @property
    def foi_ratio(self) -> float:
        return float(self.debt_service_inr / self.monthly_inflow_inr) if self.monthly_inflow_inr else 1.0

    def to_public_dict(self) -> dict[str, Any]:
        """Return a dashboard-safe representation, excluding account-like data and truth labels."""
        data = asdict(self)
        for key in ("scenario_truth", "aa_consent_token", "gst_consent_token", "user_reply",
                    "statement_opening_inr", "statement_credits_inr", "statement_debits_inr",
                    "statement_reported_closing_inr"):
            data.pop(key, None)
        if not self.bureau_consent:
            data.pop("bureau_score", None)
            data.pop("recent_dpd_30", None)
        if not self.aa_consent or not self.aa_consent_token:
            for key in ("monthly_inflow_inr", "monthly_outflow_inr", "debt_service_inr", "average_balance_inr", "cashflow_volatility"):
                data.pop(key, None)
        for key, value in list(data.items()):
            if isinstance(value, Decimal):
                data[key] = str(value)
        if self.aa_consent and self.aa_consent_token:
            data["foir"] = round(self.foi_ratio, 4)
        return data


@dataclass
class AgentEvent:
    event_id: str
    borrower_id: str
    agent: str
    stage: str
    decision: str
    reason_code: str = ""
    evidence_ids: list[str] = field(default_factory=list)
    details: dict[str, Any] = field(default_factory=dict)


@dataclass
class BorrowerDecision:
    borrower_id: str
    source: str
    city: str
    intent_score: float
    consent_state: str
    prequalification: str
    risk_band: str
    final_status: str
    reason_codes: list[str]
    fraud_flags: list[str]
    outreach_status: str
    outreach_language: str | None
    outreach_draft: str | None
    vkyc_ready: bool
    policy_citations: list[dict[str, str]]
    trace: list[AgentEvent]
    economics: dict[str, Any] | None = None

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)
