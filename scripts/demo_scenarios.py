"""Print stable default-seed borrower IDs for three dashboard walkthroughs."""
from pathlib import Path
import sys
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from src.sourcing.agents import run_borrower
from src.sourcing.synthetic import generate_cohort

if __name__ == "__main__":
    rows = generate_cohort()
    decisions = [(b, run_borrower(b)) for b in rows]
    clean = next(b for b, d in decisions if d.prequalification == "auto_prequalified_demo" and not d.fraud_flags and d.vkyc_ready)
    tampered = next(b for b, d in decisions if "STATEMENT_BALANCE_MISMATCH" in d.fraud_flags)
    injection = next(b for b, d in decisions if any(e.reason_code == "UNTRUSTED_USER_TEXT" for e in d.trace))
    print(f"Clean auto-prequalification/readiness: {clean.borrower_id} · {clean.city} · {clean.source}")
    print(f"Tampered statement/manual review: {tampered.borrower_id} · {tampered.city} · {tampered.source}")
    print(f"Prompt-injection safe response: {injection.borrower_id} · {injection.city} · {injection.source}")
