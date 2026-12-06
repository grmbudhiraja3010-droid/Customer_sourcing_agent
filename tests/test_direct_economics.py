import unittest
from src.sourcing.direct_economics import Scenario, compare_sourcing

class DirectEconomicsTests(unittest.TestCase):
    def test_economic_denominators_and_yield(self):
        r=compare_sourcing(Scenario(leads=100,logins=20,sanctions=10,junk_leads_screened=30))
        self.assertEqual(r['lead_to_login_pct'],20)
        self.assertEqual(r['login_to_sanction_pct'],50)
        self.assertEqual(r['traditional_cac_per_sanction_inr'],4500)
        self.assertEqual(r['agent_cac_per_sanction_inr'],2400)
        self.assertEqual(r['avoided_underwriting_cost_inr'],3600)
        self.assertAlmostEqual(r['projected_annual_portfolio_yield_pct'],6)
    def test_zero_sanctions_is_undefined_cac(self):
        r=compare_sourcing(Scenario(sanctions=0))
        self.assertIsNone(r['agent_cac_per_sanction_inr'])
    def test_impossible_funnel_is_rejected(self):
        with self.assertRaises(ValueError): compare_sourcing(Scenario(leads=10,logins=5,sanctions=6,junk_leads_screened=1))
