"""Small local policy corpus with links to authoritative public RBI sources."""
from __future__ import annotations

import re
from dataclasses import dataclass


@dataclass(frozen=True)
class PolicyChunk:
    policy_id: str
    title: str
    text: str
    source_url: str
    reference: str


POLICIES = (
    PolicyChunk("RBI-DL-2025-7", "Creditworthiness before lending", "A regulated entity should capture and assess the borrower's economic profile, including minimum relevant information, before extending a loan. A synthetic prequalification is only a demo and cannot replace lender underwriting.", "https://www.rbi.org.in/Scripts/BS_ViewMasDirections.aspx?id=12848", "Digital Lending Directions, 2025, paragraph 7"),
    PolicyChunk("RBI-DL-2025-12", "Need-based data collection and consent", "Data collection by a lending service provider should be need-based and supported by prior explicit consent with an audit trail. Borrowers should be able to deny or revoke consent; third-party sharing requires explicit consent.", "https://www.rbi.org.in/Scripts/BS_ViewMasDirections.aspx?id=12848", "Digital Lending Directions, 2025, paragraph 12"),
    PolicyChunk("RBI-DL-2025-3", "Regulated entity responsibility", "The regulated entity remains responsible for its lending service provider's acts and omissions and should conduct appropriate due diligence and oversight.", "https://www.rbi.org.in/Scripts/BS_ViewMasDirections.aspx?id=12848", "Digital Lending Directions, 2025, paragraph 3"),
    PolicyChunk("RBI-AA-2016", "Account Aggregator consent", "Financial information is shared through an Account Aggregator on the basis of a valid consent artefact describing purpose, recipient, information and duration; the mock tool enforces a consent token before returning data.", "https://www.rbi.org.in/Scripts/BS_ViewMasDirections.aspx?id=10598", "Master Direction - Non-Banking Financial Company - Account Aggregator"),
    PolicyChunk("RBI-KFS-2024", "Key Facts Statement", "Retail and MSME term loan offers require a Key Facts Statement with key loan terms and charges as applicable. This sandbox only produces an illustrative draft and does not certify regulatory compliance.", "https://www.rbi.org.in/Scripts/BS_ViewMasDirections.aspx?id=12618", "Key Facts Statement (KFS) for Loans & Advances"),
    PolicyChunk("DPDP-CONSENT", "Purpose-limited personal data", "Personal data processing should be purpose-specific and based on a valid lawful basis and notice/consent as applicable. This demo uses synthetic data only and must not be populated with real borrower PII.", "https://www.meity.gov.in/data-protection-framework", "Digital Personal Data Protection framework"),
    PolicyChunk("TRAI-DND", "Contact preference guardrail", "The demo suppresses marketing outreach when a number is marked DND or marketing consent is absent. Production contact must follow applicable TRAI preference and consent requirements.", "https://www.trai.gov.in/consumer-info/telecom-commercial-communications", "Telecom Commercial Communications Customer Preference Regulations"),
    PolicyChunk("DEMO-FOIR-55", "Illustrative affordability policy", "In the synthetic demonstration existing monthly debt divided by monthly inflow above 55 percent leads to a policy stop or manual review. This is a fictional demo rule and not an RBI threshold or bank policy.", "", "Synthetic demo policy; version 1"),
    PolicyChunk("DEMO-DOCUMENTS", "Illustrative surrogate and document review", "Synthetic borderline cases require human review and supporting documents. Missing or inconsistent statements and identity mismatches prevent automatic progression.", "", "Synthetic demo review procedure; version 1"),
    PolicyChunk("DEMO-RATE", "Illustrative rate card", "The example uses a 24 percent nominal annual rate on a 200000 INR principal over 24 months. Actual offers, fees, and APR must be supplied by the lender.", "", "Synthetic example rate card; version 1"),
)


def search_policy(query: str, limit: int = 4) -> list[dict[str, str | float]]:
    terms = set(re.findall(r"[a-z0-9]+", query.lower()))
    ranked = []
    for p in POLICIES:
        tokens = set(re.findall(r"[a-z0-9]+", (p.title + " " + p.text + " " + p.reference).lower()))
        score = len(terms & tokens) / max(1, len(terms))
        if score:
            ranked.append((score, p))
    ranked.sort(key=lambda item: (-item[0], item[1].policy_id))
    return [{"policy_id": p.policy_id, "title": p.title, "text": p.text, "source_url": p.source_url, "reference": p.reference, "score": round(score, 3)} for score, p in ranked[:limit]]
