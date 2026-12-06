import unittest
from dataclasses import replace
from src.sourcing.agents import run_borrower
from src.sourcing.critic import review_decision
from src.sourcing.synthetic import generate_cohort
from src.sourcing.strategy import compare_policy

class LoopTests(unittest.TestCase):
    def test_critic_repairs_dnd_violation_and_logs_retry(self):
        b=replace(generate_cohort()[0],dnd_registered=True)
        d=run_borrower(b); d.outreach_status='draft_ready'; d.outreach_draft='offer'
        result=review_decision(b,d,.55)
        self.assertEqual(d.outreach_status,'suppressed'); self.assertIsNone(d.outreach_draft)
        self.assertEqual(result['attempts'],2); self.assertEqual(result['status'],'validated')
    def test_unrepairable_missing_citations_fails_closed(self):
        b=generate_cohort()[0]; d=run_borrower(b); d.policy_citations=[]
        result=review_decision(b,d,.55)
        self.assertEqual(result['status'],'blocked'); self.assertEqual(result['attempts'],4)
        self.assertNotEqual(d.prequalification,'auto_prequalified_demo'); self.assertIsNone(d.outreach_draft)
    def test_strategy_same_threshold_has_zero_change(self):
        r=compare_policy(.55,500)
        self.assertEqual(r['difference'],0); self.assertEqual(r['status'],'simulation_only')
    def test_bad_threshold_rejected(self):
        with self.assertRaises(ValueError): compare_policy(.99,500)
