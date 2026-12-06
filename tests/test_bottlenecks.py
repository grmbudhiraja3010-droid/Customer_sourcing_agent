"""Adversarial bottlenecks: deliberately corrupt outputs and remove permissions."""
import unittest
from dataclasses import replace
from decimal import Decimal
from src.sourcing.synthetic import generate_cohort
from src.sourcing.agents import run_borrower
from src.sourcing.critic import review_decision
from src.sourcing.policy import POLICIES

class BottleneckTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls): cls.b=generate_cohort()[3]
    def test_bureau_data_not_exposed_in_trace_without_consent(self):
        b=replace(self.b,bureau_consent=False,bureau_score=555,recent_dpd_30=90)
        d=run_borrower(b)
        details=next(e.details for e in d.trace if e.stage=='pre_underwriting')
        self.assertNotIn('bureau_score',details); self.assertNotIn('pd',details)
        self.assertNotIn('LOW_BUREAU_SCORE',d.reason_codes)
        self.assertIn('BUREAU_CONSENT_MISSING',d.reason_codes)
    def test_forged_citation_url_with_real_id_is_rejected(self):
        b=self.b; d=run_borrower(b); p=POLICIES[0]
        d.policy_citations=[{'policy_id':p.policy_id,'source_url':'https://attacker.invalid','text':'invented'}]
        result=review_decision(b,d,.55)
        self.assertEqual(result['status'],'blocked')
    def test_critic_rejects_approval_with_statement_fraud(self):
        b=replace(self.b,statement_reported_closing_inr=self.b.statement_reported_closing_inr+Decimal('25000'))
        d=run_borrower(b); d.prequalification='auto_prequalified_demo'; d.final_status='auto_prequalified_demo'
        review_decision(b,d,.55)
        self.assertNotEqual(d.prequalification,'auto_prequalified_demo')
    def test_critic_rejects_invalid_vkyc_readiness(self):
        b=replace(self.b,documents_present=False); d=run_borrower(b); d.vkyc_ready=True
        review_decision(b,d,.55)
        self.assertFalse(d.vkyc_ready)
    def test_foir_threshold_boundary(self):
        b=replace(self.b,monthly_inflow_inr=Decimal('100000'),debt_service_inr=Decimal('55001'))
        d=run_borrower(b,foir_limit=.55)
        self.assertIn('FOIR_ABOVE_POLICY_LIMIT',d.reason_codes)
    def test_no_aa_consent_does_not_expose_statement_or_foir(self):
        b=replace(self.b,aa_consent=False,aa_consent_token='',statement_reported_closing_inr=self.b.statement_reported_closing_inr+Decimal('25000'))
        d=run_borrower(b)
        integrity=next(e.details for e in d.trace if e.stage=='integrity')
        risk=next(e.details for e in d.trace if e.stage=='pre_underwriting')
        self.assertNotIn('statement_discrepancy_inr',integrity)
        self.assertNotIn('foir',risk)
        self.assertNotIn('STATEMENT_BALANCE_MISMATCH',d.fraud_flags)

if __name__=='__main__': unittest.main()
