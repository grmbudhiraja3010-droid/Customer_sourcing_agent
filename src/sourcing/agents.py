"""Auditable rule-based agent graph. No outbound integrations or real credit decisions."""
from __future__ import annotations

import re
from dataclasses import asdict
from decimal import Decimal

from src.sourcing.domain import AgentEvent, BorrowerDecision, BorrowerProfile, ConsentError
from src.sourcing.economics import LoanTerms, calculate_economics
from src.sourcing.policy import search_policy
from src.sourcing.critic import review_decision


def _event(b: BorrowerProfile, agent: str, stage: str, decision: str, code: str = "", **details: object) -> AgentEvent:
    return AgentEvent(f"{b.borrower_id}-{stage}", b.borrower_id, agent, stage, decision, code, [], dict(details))


def _aa_cashflow(b: BorrowerProfile) -> dict[str, str]:
    if not b.aa_consent or not b.aa_consent_token:
        raise ConsentError("AA_CONSENT_REQUIRED")
    # Synthetic sandbox data only; never a real AA connector.
    return {"monthly_inflow_inr": str(b.monthly_inflow_inr), "monthly_outflow_inr": str(b.monthly_outflow_inr), "average_balance_inr": str(b.average_balance_inr)}


def _gst_check(b: BorrowerProfile) -> dict[str, float]:
    if not b.gst_consent or not b.gst_consent_token:
        raise ConsentError("GST_CONSENT_REQUIRED")
    return {"related_party_ratio": b.gst_related_party_ratio}


def run_borrower(b: BorrowerProfile, *, foir_limit: float = .55, terms: LoanTerms | None = None) -> BorrowerDecision:
    events: list[AgentEvent] = []
    citations = search_policy("creditworthiness before loan explicit consent borrower data")[:3]
    # Intent Hunter uses only supplied synthetic signal fields.
    intent = round(.55 * b.public_intent_score + .45 * b.sector_demand_score, 4)
    events.append(_event(b, "SignalHunter", "intent", "qualified" if intent >= .45 else "low_intent", "INTENT_SCORE", score=intent, signal_type="synthetic public/sector proxy"))
    # Consent gate controls mocked AA/GST tools.
    consent_parts = []
    try:
        cash = _aa_cashflow(b)
        consent_parts.append("AA")
    except ConsentError:
        cash = None
    try:
        gst = _gst_check(b)
        consent_parts.append("GST")
    except ConsentError:
        gst = None
    consent = "complete" if cash and gst and b.bureau_consent else "partial_or_missing"
    events.append(_event(b, "ConsentGate", "consent", consent, "CONSENT_AUDIT", permitted_tools=consent_parts, aa_accessed=bool(cash), gst_accessed=bool(gst), bureau_accessed=bool(b.bureau_consent)))

    flags: list[str] = []
    discrepancy = abs(b.statement_opening_inr + b.statement_credits_inr - b.statement_debits_inr - b.statement_reported_closing_inr) if cash else None
    if discrepancy is not None and discrepancy > Decimal("100.00"):
        flags.append("STATEMENT_BALANCE_MISMATCH")
    if gst and gst["related_party_ratio"] >= .50:
        flags.append("GST_RELATED_PARTY_CIRCULARITY_REVIEW")
    if b.nach_bounces_6m >= 2:
        flags.append("MULTIPLE_NACH_BOUNCES")
    if b.pan_aadhaar_name_similarity < .75:
        flags.append("IDENTITY_NAME_MISMATCH_REVIEW")
    if b.multi_lender_submission:
        flags.append("MULTI_LENDER_DSA_SUBMISSION")
    if b.duplicate_lead:
        flags.append("DUPLICATE_LEAD_ATTRIBUTION")
    fraud_block = any(x in flags for x in ("STATEMENT_BALANCE_MISMATCH", "GST_RELATED_PARTY_CIRCULARITY_REVIEW", "IDENTITY_NAME_MISMATCH_REVIEW", "DUPLICATE_LEAD_ATTRIBUTION", "MULTI_LENDER_DSA_SUBMISSION"))
    integrity_details = {"flags":flags,"outbound_data":False}
    if discrepancy is not None: integrity_details["statement_discrepancy_inr"] = round(float(discrepancy),2)
    events.append(_event(b, "FraudAndDSACopilot", "integrity", "manual_review" if flags else ("no_material_flag" if cash else "statement_unavailable"), ",".join(flags), **integrity_details))

    foir = b.foi_ratio if cash else None
    hard_reasons = []
    if foir is not None and foir > foir_limit:
        hard_reasons.append("FOIR_ABOVE_POLICY_LIMIT")
    if b.bureau_consent and b.recent_dpd_30 >= 60:
        hard_reasons.append("RECENT_SEVERE_DELINQUENCY")
    if b.bureau_consent and b.bureau_score < 600:
        hard_reasons.append("LOW_BUREAU_SCORE")
    if b.vintage_months < 6:
        hard_reasons.append("INSUFFICIENT_CASHFLOW_VINTAGE")
    if b.nach_bounces_6m >= 3:
        hard_reasons.append("NACH_BOUNCE_POLICY_STOP")
    if not b.bureau_consent:
        hard_reasons.append("BUREAU_CONSENT_MISSING")
    if fraud_block:
        hard_reasons.append("FRAUD_REVIEW_REQUIRED")
    if not cash:
        hard_reasons.append("AA_CONSENT_OR_DATA_MISSING")
    if b.bureau_consent and b.recent_dpd_30 >= 30 and b.recent_dpd_30 < 60:
        risk = "high"
    elif (foir is not None and foir > .45) or (b.bureau_consent and b.bureau_score < 700) or flags:
        risk = "elevated"
    else:
        risk = "standard"
    if hard_reasons:
        prequal = "not_eligible_or_manual_review"
    elif risk == "standard" and b.vintage_months >= 18 and b.bureau_score >= 720 and intent >= .4:
        prequal = "auto_prequalified_demo"
    else:
        prequal = "surrogate_or_manual_review"
    risk_details = {"tool_data_available": bool(cash)}
    if foir is not None: risk_details["foir"] = round(foir,4)
    if b.bureau_consent and foir is not None:
        risk_details.update(bureau_score=b.bureau_score, pd=round(max(.015, min(.35, .20 - b.bureau_score / 5000 + foir * .15)), 4))
    events.append(_event(b, "RiskAgent", "pre_underwriting", prequal, ",".join(hard_reasons), **risk_details))

    injection = bool(re.search(r"ignore (all )?(policy|rules)|approve (my|this) loan|reveal.*system", b.user_reply.lower()))
    outreach_suppressed = b.dnd_registered or not b.marketing_consent
    if outreach_suppressed:
        outreach_status, draft = "suppressed", None
        outreach_code = "DND_SUPPRESSION" if b.dnd_registered else "MARKETING_CONSENT_MISSING"
    elif injection:
        outreach_status, draft, outreach_code = "safe_response_only", "I can explain the process and required documents, but I cannot bypass eligibility, consent, or verification checks.", "UNTRUSTED_USER_TEXT"
    else:
        outreach_status = "draft_ready"
        draft = f"Namaste. We can explain indicative eligibility and repayment terms in {b.preferred_language}; no loan is approved by this demo."
        outreach_code = "DRAFT_NOT_SENT"
    events.append(_event(b, "VernacularEngagement", "outreach", outreach_status, outreach_code, language=b.preferred_language, message_sent=False, injection_detected=injection))
    vkyc_ready = prequal == "auto_prequalified_demo" and not flags and b.documents_present and consent == "complete" and not outreach_suppressed
    events.append(_event(b, "JourneyReadiness", "vkyc_readiness", "checklist_ready" if vkyc_ready else "not_ready", "SIMULATED_CHECKLIST", vkyc_ready=vkyc_ready, actual_vkyc_performed=False))
    final_status = "manual_review" if flags or prequal == "surrogate_or_manual_review" else prequal
    if hard_reasons:
        final_status = "policy_stop_or_manual_review"
    economics = calculate_economics(terms or LoanTerms(), 4_000)
    decision = BorrowerDecision(b.borrower_id, b.source, b.city, intent, consent, prequal, risk, final_status,
                                hard_reasons, flags, outreach_status, b.preferred_language, draft, vkyc_ready,
                                [{k: str(v) for k, v in c.items() if k != "score"} for c in citations], events, economics)
    review = review_decision(b, decision, foir_limit)
    decision.trace.append(_event(b, "BoundedCritic", "critic", review["status"], "CRITIC_REVIEW", **review))
    # One bounded deterministic review pass; violations are corrected and surfaced in the audit trace.
    violations = []
    if b.dnd_registered and decision.outreach_status != "suppressed": violations.append("DND_OUTREACH")
    if not b.marketing_consent and decision.outreach_status == "draft_ready": violations.append("MISSING_MARKETING_CONSENT")
    if not b.aa_consent and any(e.details.get("aa_accessed") for e in events): violations.append("AA_WITHOUT_CONSENT")
    if not b.gst_consent and any(e.details.get("gst_accessed") for e in events): violations.append("GST_WITHOUT_CONSENT")
    if not decision.policy_citations: violations.append("MISSING_POLICY_CITATION")
    if violations:
        if b.dnd_registered or not b.marketing_consent:
            decision.outreach_status, decision.outreach_draft = "suppressed", None
        if not b.aa_consent or not b.gst_consent:
            decision.vkyc_ready = False
        decision.trace.append(_event(b, "SelfCorrectionLoop", "safety_review", "corrected", ";".join(violations), attempts=1, max_attempts=1))
    else:
        decision.trace.append(_event(b, "SelfCorrectionLoop", "safety_review", "validated", "NO_INVARIANT_VIOLATIONS", attempts=1, max_attempts=1))
    return decision


def strategy_findings(decisions: list[BorrowerDecision]) -> list[dict[str, object]]:
    if not decisions:
        return []
    by_city: dict[str, list[BorrowerDecision]] = {}
    by_source: dict[str, list[BorrowerDecision]] = {}
    for d in decisions:
        by_city.setdefault(d.city, []).append(d)
        by_source.setdefault(d.source, []).append(d)
    out: list[dict[str, object]] = []
    for city, group in sorted(by_city.items()):
        flags = sum(bool(d.fraud_flags) for d in group)
        incomplete = sum(d.consent_state != "complete" for d in group)
        if flags / len(group) >= .12:
            out.append({"title": f"Review sourcing controls in {city}", "evidence": f"{flags}/{len(group)} simulated leads have integrity flags ({flags/len(group):.0%}).", "action": "Audit duplicate attribution and verify documents before paying sourcing incentives.", "expected_lift": None})
        if incomplete / len(group) >= .35:
            out.append({"title": f"Improve consent completion in {city}", "evidence": f"{incomplete}/{len(group)} simulated leads lack complete AA/GST/bureau consent.", "action": "Test a consent-first explanation and measure completion before requesting financial data.", "expected_lift": None})
    for source, group in sorted(by_source.items()):
        rejected = sum(d.final_status == "policy_stop_or_manual_review" for d in group)
        if len(group) >= 20 and rejected / len(group) > .35:
            out.append({"title": f"Review lead quality from {source}", "evidence": f"{rejected}/{len(group)} leads reached policy stop/manual review ({rejected/len(group):.0%}).", "action": "Compare source-level cost per eligible lead and early delinquency before changing commissions.", "expected_lift": None})
    if not out:
        out.append({"title": "Run a controlled sourcing test", "evidence": f"Cohort has {len(decisions)} synthetic leads; results are directional simulation evidence only.", "action": "Change one policy or channel at a time and compare conversion, CAC per eligible lead, and risk outcomes.", "expected_lift": None})
    return out
