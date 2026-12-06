"""Direct-sourcing scenario calculations with explicit inputs and denominators."""
from dataclasses import dataclass, asdict

@dataclass(frozen=True)
class Scenario:
    leads: int = 1000
    traditional_cost_per_lead: float = 450
    agent_cost_per_lead: float = 240
    logins: int = 250
    sanctions: int = 100
    junk_leads_screened: int = 400
    underwriting_cost_per_lead: float = 120
    annual_interest_rate: float = .20
    funding_rate: float = .09
    expected_credit_loss_rate: float = .04
    servicing_rate: float = .01

def compare_sourcing(s: Scenario) -> dict:
    if s.leads <= 0 or not 0 <= s.sanctions <= s.logins <= s.leads or not 0 <= s.junk_leads_screened <= s.leads:
        raise ValueError("Require positive leads, sanctions <= logins <= leads, and screened junk <= leads")
    if min(s.traditional_cost_per_lead, s.agent_cost_per_lead, s.underwriting_cost_per_lead) < 0:
        raise ValueError("Costs cannot be negative")
    if any(not 0 <= x <= 1 for x in (s.annual_interest_rate,s.funding_rate,s.expected_credit_loss_rate,s.servicing_rate)):
        raise ValueError("Rates must be between zero and one")
    traditional=s.leads*s.traditional_cost_per_lead
    agent=s.leads*s.agent_cost_per_lead
    return {"assumptions":asdict(s),"traditional_acquisition_cost_inr":traditional,"agent_acquisition_cost_inr":agent,
            "traditional_cac_per_sanction_inr":round(traditional/s.sanctions,2) if s.sanctions else None,
            "agent_cac_per_sanction_inr":round(agent/s.sanctions,2) if s.sanctions else None,
            "cac_reduction_pct":round((traditional-agent)/traditional*100,2) if traditional else None,
            "lead_to_login_pct":round(s.logins/s.leads*100,2),"login_to_sanction_pct":round(s.sanctions/s.logins*100,2) if s.logins else None,
            "avoided_underwriting_cost_inr":s.junk_leads_screened*s.underwriting_cost_per_lead,
            "projected_annual_portfolio_yield_pct":round((s.annual_interest_rate-s.funding_rate-s.expected_credit_loss_rate-s.servicing_rate)*100,2),
            "note":"Illustrative inputs; same assumed sanction count for both channels. Savings and yield are scenarios, not observed results. Avoided underwriting cost assumes every screened junk lead would otherwise have been reviewed."}
