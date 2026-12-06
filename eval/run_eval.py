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
    print(json.dumps({"report":str(out),"scenario_mix":report["scenario_mix"],"evaluation":report["evaluation"],"integrity_flagged":report["integrity_flagged"]},indent=2))
