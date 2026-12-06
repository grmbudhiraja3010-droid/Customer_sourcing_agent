"""Transparent co-lending math; principal is shared 90% bank / 10% partner."""
from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class LoanTerms:
    principal_inr: float = 200_000
    annual_apr: float = .24
    tenor_months: int = 24
    bank_funding_cost: float = .085
    partner_funding_cost: float = .14
    expected_pd: float = .06
    lgd: float = .65
    servicing_cost_inr: float = 1_200
    sourcing_fee_inr: float = 3_000
    bank_hurdle_rate: float = .12
    bank_share: float = .90
    partner_share: float = .10
    processing_fee_inr: float | None = None

    def validate(self) -> None:
        if self.principal_inr <= 0 or self.tenor_months <= 0:
            raise ValueError("Principal and tenor must be positive")
        if abs(self.bank_share + self.partner_share - 1) > 1e-9:
            raise ValueError("Co-lending shares must sum to 100%")
        if not 0 <= self.bank_share <= 1 or not 0 <= self.partner_share <= 1:
            raise ValueError("Each co-lending share must be between 0 and 100%")
        if not 0 <= self.expected_pd <= 1 or not 0 <= self.lgd <= 1:
            raise ValueError("PD and LGD must be between 0 and 1")
        if self.annual_apr < 0 or self.bank_funding_cost < 0 or self.partner_funding_cost < 0:
            raise ValueError("Rates cannot be negative")


def calculate_economics(terms: LoanTerms, acquisition_cost_inr: float = 4_000) -> dict[str, float | bool]:
    """Approximate first-year unit economics, explicitly not a bank pricing engine."""
    terms.validate()
    p = terms.principal_inr
    bank_book, partner_book = p * terms.bank_share, p * terms.partner_share
    annual_interest = p * terms.annual_apr
    expected_loss = p * terms.expected_pd * terms.lgd
    bank_income = annual_interest * terms.bank_share
    bank_funding = bank_book * terms.bank_funding_cost
    bank_loss = expected_loss * terms.bank_share
    bank_net = bank_income - bank_funding - bank_loss - terms.servicing_cost_inr * terms.bank_share
    partner_income = annual_interest * terms.partner_share + terms.sourcing_fee_inr
    partner_funding = partner_book * terms.partner_funding_cost
    partner_loss = expected_loss * terms.partner_share
    partner_net = partner_income - partner_funding - partner_loss - terms.servicing_cost_inr * terms.partner_share - acquisition_cost_inr
    blended_cac = acquisition_cost_inr + terms.sourcing_fee_inr
    return {
        "principal_inr": round(p, 2), "bank_principal_inr": round(bank_book, 2),
        "partner_principal_inr": round(partner_book, 2), "bank_share_pct": terms.bank_share * 100,
        "partner_share_pct": terms.partner_share * 100, "annual_interest_pool_inr": round(annual_interest, 2),
        "expected_credit_loss_inr": round(expected_loss, 2), "bank_estimated_net_inr": round(bank_net, 2),
        "bank_estimated_yield": round(bank_net / bank_book, 4), "bank_hurdle_rate": terms.bank_hurdle_rate,
        "bank_meets_hurdle": bank_net / bank_book >= terms.bank_hurdle_rate,
        "partner_estimated_net_inr": round(partner_net, 2), "partner_estimated_yield": round(partner_net / partner_book, 4),
        "acquisition_cost_inr": round(acquisition_cost_inr, 2), "sourcing_fee_inr": terms.sourcing_fee_inr,
        "blended_cac_inr": round(blended_cac, 2), "model_note": "Illustrative simple annual economics; excludes amortisation, tax, timing and regulatory accounting.",
        "illustrative_kfs_draft": draft_kfs(terms),
    }


def draft_kfs(terms: LoanTerms) -> dict[str, object]:
    """Indicative repayment calculation with lender-specific disclosure fields left unresolved."""
    terms.validate()
    rate = terms.annual_apr / 12
    n = terms.tenor_months
    emi = terms.principal_inr / n if rate == 0 else terms.principal_inr * rate * (1 + rate) ** n / ((1 + rate) ** n - 1)
    return {
        "document_type": "illustrative_kfs_draft_not_for_issue", "principal_inr": round(terms.principal_inr, 2),
        "nominal_annual_rate_pct": round(terms.annual_apr * 100, 3), "tenor_months": n,
        "indicative_monthly_instalment_inr": round(emi, 2), "indicative_total_instalments_inr": round(emi * n, 2),
        "processing_fee_inr": terms.processing_fee_inr, "regulated_lender_name": None, "key_facts_apr": None,
        "penal_charges_and_all_other_fees": None, "cooling_off_period": None,
        "disclosure_note": "Incomplete illustrative draft. Lender identity, APR computation, fee schedule, and applicable KFS fields must be supplied and validated by the regulated lender before issuance.",
    }
