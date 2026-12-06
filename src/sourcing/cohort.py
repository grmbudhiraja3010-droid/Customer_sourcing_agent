"""Cohort run, measurable summaries and evaluation against synthetic labels."""
from __future__ import annotations
from collections import Counter, defaultdict
from src.sourcing.agents import run_borrower, strategy_findings
from src.sourcing.economics import LoanTerms, calculate_economics
from src.sourcing.synthetic import generate_cohort

def run_cohort(count: int = 1000, seed: int = 20261206, foir_limit: float = .55) -> dict[str, object]:
    borrowers = generate_cohort(count, seed)
    decisions = [run_borrower(b, foir_limit=foir_limit) for b in borrowers]
    statuses = Counter(d.final_status for d in decisions)
    bands = Counter(b.scenario_truth for b in borrowers)
    cities = defaultdict(lambda: {"leads": 0, "eligible": 0, "integrity_flags": 0, "dnd": 0})
    sources = defaultdict(lambda: {"leads": 0, "eligible": 0, "integrity_flags": 0, "policy_stops": 0, "duplicates": 0, "multi_lender": 0})
    for b, d in zip(borrowers, decisions):
        c = cities[b.city]; c["leads"] += 1; c["eligible"] += int(d.prequalification == "auto_prequalified_demo"); c["integrity_flags"] += int(bool(d.fraud_flags)); c["dnd"] += int(b.dnd_registered)
        s = sources[b.source]; s["leads"] += 1; s["eligible"] += int(d.prequalification == "auto_prequalified_demo"); s["integrity_flags"] += int(bool(d.fraud_flags)); s["policy_stops"] += int(d.final_status == "policy_stop_or_manual_review"); s["duplicates"] += int(b.duplicate_lead); s["multi_lender"] += int(b.multi_lender_submission)
    economics = calculate_economics(LoanTerms())
    return {"count": len(borrowers), "scenario_mix": {k: {"count": v, "share": round(v/len(borrowers), 4)} for k,v in bands.items()},
      "funnel": {"signals_scanned": len(borrowers), "intent_qualified": sum(d.intent_score >= .45 for d in decisions), "auto_prequalified": sum(d.prequalification == "auto_prequalified_demo" for d in decisions), "vkyc_checklist_ready": sum(d.vkyc_ready for d in decisions), "sanctioned": 0},
      "decisions": dict(statuses), "decision_counts": {"auto_prequalified": sum(d.prequalification == "auto_prequalified_demo" for d in decisions), "policy_stopped_or_review": sum(d.final_status == "policy_stop_or_manual_review" for d in decisions), "fraud_flagged": sum(bool(d.fraud_flags) for d in decisions)}, "integrity_flagged": sum(bool(d.fraud_flags) for d in decisions), "dnd_suppressed": sum(d.outreach_status == "suppressed" for d in decisions),
      "by_city": dict(cities), "by_source": dict(sources), "economics": economics, "strategy": strategy_findings(decisions),
      "borrowers": borrowers, "decision_rows": decisions, "evaluation": evaluate(borrowers, decisions),
      "note": "Synthetic cohort only; prequalification is not a credit sanction or a claim about real conversion lift."}

def evaluate(borrowers, decisions) -> dict[str, object]:
    truth = [b.scenario_truth == "prime" for b in borrowers]
    pred = [d.prequalification == "auto_prequalified_demo" for d in decisions]
    tp=sum(a and b for a,b in zip(truth,pred)); fp=sum((not a) and b for a,b in zip(truth,pred)); fn=sum(a and not b for a,b in zip(truth,pred))
    return {"label":"generator scenario=prime; not observed repayment outcome", "precision":round(tp/(tp+fp),4) if tp+fp else 0, "recall":round(tp/(tp+fn),4) if tp+fn else 0, "false_positives":fp, "false_negatives":fn, "true_positives":tp, "caution":"Synthetic scenario agreement is not predictive validation; no real credit performance data is included."}

def public_borrower(b): return b.to_public_dict()
def public_decision(d): return d.to_dict()
