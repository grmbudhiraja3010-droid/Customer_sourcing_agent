"""Evaluation report against generator labels and mandatory adverse-control checks."""
import json
from pathlib import Path
from src.sourcing.cohort import run_cohort

if __name__ == "__main__":
    result = run_cohort()
    report = {k:v for k,v in result.items() if k not in ("borrowers","decision_rows")}
    out = Path(__file__).resolve().parents[1] / "reports" / "cohort_evaluation.json"
    out.parent.mkdir(exist_ok=True)
    out.write_text(json.dumps(report,indent=2),encoding="utf-8")
    print(json.dumps({"report":str(out),"decision_counts":report["decision_counts"],"count_definitions":"auto_prequalified is not sanctioned; policy_stopped_or_review combines stops with manual review; fraud_flagged is an integrity flag and may overlap", "scenario_mix":report["scenario_mix"],"evaluation":report["evaluation"]},indent=2))
