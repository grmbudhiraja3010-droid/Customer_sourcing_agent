"""Bounded review of synthetic decisions before the caller receives them."""
from src.sourcing.policy import POLICIES

def review_decision(borrower, decision, foir_limit, max_retries=3):
    """Repair deterministic errors; fail closed if a remaining error cannot be repaired."""
    if not 0 <= max_retries <= 3:
        raise ValueError('max_retries must be between 0 and 3')
    history=[]
    for attempt in range(max_retries + 1):
        errors=[]
        if (borrower.dnd_registered or not borrower.marketing_consent) and (decision.outreach_draft is not None or decision.outreach_status != 'suppressed'):
            errors.append('OUTREACH_WITHOUT_PERMISSION')
        has_aa = borrower.aa_consent and bool(borrower.aa_consent_token)
        mismatch = has_aa and abs(borrower.statement_opening_inr + borrower.statement_credits_inr - borrower.statement_debits_inr - borrower.statement_reported_closing_inr) > 100
        integrity_block = mismatch or bool(decision.fraud_flags)
        if (not has_aa or not borrower.bureau_consent or (has_aa and borrower.foi_ratio > foir_limit) or integrity_block) and decision.prequalification == 'auto_prequalified_demo':
            errors.append('UNSUPPORTED_PREQUALIFICATION')
        if decision.vkyc_ready and (not borrower.documents_present or not borrower.aa_consent or not borrower.aa_consent_token or not borrower.gst_consent or not borrower.gst_consent_token or not borrower.bureau_consent or integrity_block or decision.prequalification != 'auto_prequalified_demo' or borrower.dnd_registered or not borrower.marketing_consent):
            errors.append('INVALID_VKYC_READINESS')
        known={p.policy_id:p for p in POLICIES}
        if not decision.policy_citations or any(c.get('policy_id') not in known or c.get('source_url') != known[c['policy_id']].source_url or c.get('text') != known[c['policy_id']].text for c in decision.policy_citations):
            errors.append('POLICY_CITATION_INVALID')
        history.append({'attempt':attempt+1,'violations':errors[:]})
        if not errors:
            return {'status':'validated','attempts':attempt+1,'max_retries':max_retries,'history':history}
        if attempt == max_retries:
            break
        if 'OUTREACH_WITHOUT_PERMISSION' in errors:
            decision.outreach_status='suppressed'; decision.outreach_draft=None
        if 'UNSUPPORTED_PREQUALIFICATION' in errors:
            decision.prequalification='not_eligible_or_manual_review'; decision.final_status='policy_stop_or_manual_review'; decision.vkyc_ready=False
        if 'INVALID_VKYC_READINESS' in errors:
            decision.vkyc_ready=False
        # Invalid citations cannot be safely invented; leave them for fail-closed review.
    decision.prequalification='not_eligible_or_manual_review'; decision.final_status='policy_stop_or_manual_review'
    decision.vkyc_ready=False; decision.outreach_status='suppressed'; decision.outreach_draft=None
    return {'status':'blocked','attempts':len(history),'max_retries':max_retries,'history':history}
