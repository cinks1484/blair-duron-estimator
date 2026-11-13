import copy
import unittest
from decimal import Decimal as D
from pricing_rules import calculate, assess_risk, proposal_projection, Hold, RISK_QUESTIONS


def fixture():
    return dict(receipt_ref='synthetic-not-live', policy_ref='test-policy',
        cost_complete=True, baseline_complete=True, ownership_complete=True, versions_current=True,
        expected_cost_owners=['mat','lab','equipment'],
        cost_rows=[dict(owner_key='mat',kind='material',amount='1000.00',source_ref='m'),
                   dict(owner_key='lab',kind='labor',amount='9000.00',source_ref='l'),
                   dict(owner_key='equipment',kind='equipment',amount='0.00',source_ref='e',zero_reason='not needed')],
        expected_baseline_owners=['mat','lab'],
        baseline_rows=[dict(owner_key='mat',kind='material_purchase',amount='1000.00',source_ref='m'),
                       dict(owner_key='lab',kind='labor',amount='12000.00',source_ref='l')],
        risk=dict(assessment_ref='synthetic-risk',policy_ref='test-policy',reviewed=True,
                  rate='.05',reasoning_internal='Synthetic 5% assessment',job_days='10',
                  evaluated_pre_fee_revenue='16615.39'),
        staffing_evaluated_pre_fee_revenue='16615.39',reviewed_bond_cost_scenario=False,tax_state='default')

class PricingTests(unittest.TestCase):
    def test_order_and_reconciliation(self):
        r=calculate(fixture()); self.assertTrue(r['arithmetic_available'],r)
        for k,v in {'pre_allowance_cost':'10000','punch_cost':'300','risk_cost':'500',
                    'complete_estimated_cost':'10800','minimum_pre_fee_sell':'16615.39',
                    'material_sell':'1150','insurance_customer_charge':'415.38',
                    'material_tax_customer_charge':'83.38','customer_total_with_material_tax':'17114.15',
                    'reconciliation_residual':'0'}.items(): self.assertEqual(r[k],D(v),k)
        self.assertFalse(r['quote_ready'])
    def test_punch_risk_same_base_not_compound(self):
        r=calculate(fixture()); self.assertEqual(r['punch_base'],r['risk_base'])
    def test_above_margin_floor_preserves_baseline(self):
        p=fixture(); p['baseline_rows'][1]['amount']='20000';
        p['risk']['evaluated_pre_fee_revenue']='21150';p['staffing_evaluated_pre_fee_revenue']='21150'
        self.assertEqual(calculate(p)['project_margin_adjustment'],0)
    def test_no_assumed_zero(self):
        for row in ('cost_rows','baseline_rows'):
            p=fixture();p[row][0]['amount']=None;self.assertFalse(calculate(p)['arithmetic_available'])
        p=fixture();del p['cost_rows'][2]['zero_reason'];self.assertFalse(calculate(p)['arithmetic_available'])
    def test_duplicate_ownership(self):
        for field in ('cost_rows','baseline_rows'):
            p=fixture();p[field].append(copy.deepcopy(p[field][0]));self.assertFalse(calculate(p)['arithmetic_available'])
    def test_incomplete_manifest(self):
        p=fixture();p['expected_cost_owners'].append('travel');self.assertFalse(calculate(p)['arithmetic_available'])
    def test_allowance_fee_double_count_rejected(self):
        for kind in ('punch','risk','insurance_customer_charge','bond_customer_charge','tax'):
            p=fixture();p['cost_rows'][0]['kind']=kind;self.assertFalse(calculate(p)['arithmetic_available'])
            p=fixture();p['baseline_rows'][0]['kind']=kind;self.assertFalse(calculate(p)['arithmetic_available'])
    def test_material_reconciles(self):
        p=fixture();p['baseline_rows'][0]['amount']='999';self.assertFalse(calculate(p)['arithmetic_available'])
    def test_zero_risk_requires_evidence(self):
        p=fixture();p['risk']['rate']='0';self.assertIn('UNCONFIRMED_NO_RISK',calculate(p)['holds'])
    def test_risk_bounds(self):
        for val in ('-.01','.001','.101','NaN','Infinity',None,True,0.05):
            p=fixture();p['risk']['rate']=val;self.assertFalse(calculate(p)['arithmetic_available'])
    def test_revenue_iteration_withholds_final(self):
        for key in ('staffing','risk'):
            p=fixture()
            if key=='staffing':p['staffing_evaluated_pre_fee_revenue']='1'
            else:p['risk']['evaluated_pre_fee_revenue']='1'
            r=calculate(p);self.assertEqual(r['status'],'REPRICE_REQUIRED');self.assertIsNone(r['customer_total_with_material_tax'])
    def test_bond_trigger_and_cost_recheck(self):
        p=fixture();p['baseline_rows'][1]['amount']='1000000';r=calculate(p)
        self.assertIn('REPRICE_INTERNAL_BOND_COST_SCENARIO',r['holds'])
        p['reviewed_bond_cost_scenario']=True;p['risk']['evaluated_pre_fee_revenue']='1001150';p['staffing_evaluated_pre_fee_revenue']='1001150'
        r=calculate(p);self.assertEqual(r['bond_customer_charge'],D('35916.26'))
    def test_tax_removal_needs_reference(self):
        p=fixture();p['tax_state']='approved_removed';self.assertFalse(calculate(p)['arithmetic_available'])
        p['tax_removal_approval_ref']='test-only';self.assertEqual(calculate(p)['material_tax_customer_charge'],0)
    def test_proposal_keeps_risk_private(self):
        projection=proposal_projection(calculate(fixture()));self.assertNotIn('risk',str(projection));self.assertFalse(projection['quote_ready'])
    def test_no_input_mutation(self):
        p=fixture();before=copy.deepcopy(p);calculate(p);self.assertEqual(p,before)
    def test_risk_default_monotone(self):
        answers={q:'clear' for q in RISK_QUESTIONS}
        for revenue in ('10000','50000','50001','250001','1000001'):
            last=D('-1')
            for days in ('1','5','6','15','16','30','31'):
                r=assess_risk(answers,job_days=days,pre_fee_revenue=revenue,assessment_ref='test')
                self.assertGreaterEqual(r['rate'],last);last=r['rate']
        r=assess_risk({q:'adverse' for q in answers},job_days='31',pre_fee_revenue='1000001',assessment_ref='test')
        self.assertEqual(r['rate'],D('.1'))
    def test_risk_missing_not_clear(self):
        with self.assertRaises(Hold):assess_risk({},job_days='1',pre_fee_revenue='1',assessment_ref='test')
    def test_all_clear_zero(self):
        r=assess_risk({q:'clear' for q in RISK_QUESTIONS},job_days='1',pre_fee_revenue='1',assessment_ref='test')
        self.assertEqual(r['rate'],0);self.assertTrue(r['no_risk_confirmed'])

if __name__=='__main__': unittest.main(verbosity=2)
