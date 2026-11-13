"""Synthetic cross-component tests; no real estimate fixture or admission claim."""
import sys
import unittest
from pathlib import Path
from decimal import Decimal as D, ROUND_CEILING, localcontext, Inexact, Rounded, ROUND_DOWN
from copy import deepcopy
root = Path(__file__).resolve().parents[1]
cost_path = root/'ecosystem_audit_20261113'/'cost_collection'
if not cost_path.is_dir():
    cost_path = root/'cost_collection'  # sanitized repository candidate layout
sys.path.insert(0,str(cost_path))
from collector import collect
from pricing_bridge import pricing_cost_transport
from pricing_rules import calculate, PRICING_CONTRACT
from test_pricing_rules import fixture


def fractional_packet(amounts=('0.004','0.004'), kinds=None):
    p=fixture()
    kinds=kinds or ['labor']*len(amounts)
    p['cost_rows']=[dict(owner_key=str(i),kind=k,amount=a,source_ref='synthetic') for i,(a,k) in enumerate(zip(amounts,kinds))]
    p['expected_cost_owners']=[r['owner_key'] for r in p['cost_rows']]
    p['baseline_rows']=[dict(owner_key='labor',kind='labor',amount='0.01',source_ref='synthetic')]
    p['expected_baseline_owners']=['labor']
    p['risk']['rate']='.01'
    with localcontext() as c:
        c.prec=80
        exact=sum(map(D,amounts),D(0))*D('1.04')
        price=max(D('.01'),(exact/D('.65')).quantize(D('.01'),rounding=ROUND_CEILING))
    p['risk']['evaluated_pre_fee_revenue']=str(price)
    p['staffing_evaluated_pre_fee_revenue']=str(price)
    return p


def collection(amounts=('0.004','0.004'),category='freight'):
    owners={str(i):dict(owner_key=str(i),category=category,cost=a,
            source_reference='synthetic',source_fingerprint='source-v1',cost_resource_keys=[str(i)],covers=[str(i)]) for i,a in enumerate(amounts)}
    snapshot=dict(estimate_id='synthetic-only',current_source_fingerprint='v1',component_review_available=True,
                  ledger=dict(holds=[],ledger_by_owner=owners,known_cost_subtotal='0.01'),obligations=[])
    return collect(snapshot,final_source_fingerprint='v1')

class FractionalBoundary(unittest.TestCase):
    def test_aggregate_not_per_row_round(self):
        r=calculate(fractional_packet())
        self.assertTrue(r['arithmetic_available'],r)
        self.assertEqual(r['pre_allowance_cost'],D('.008'))
        self.assertEqual(r['pre_allowance_cost_display'],D('.01'))
        self.assertEqual(r['complete_estimated_cost'],D('.00832'))
        self.assertEqual(r['minimum_pre_fee_sell'],D('.02'))
    def test_display_residual_is_explicit_not_added_cost(self):
        r=calculate(fractional_packet(('0.3333',)))
        self.assertEqual(r['complete_estimated_cost'],D('.346632'))
        self.assertEqual(r['complete_estimated_cost_display'],D('.35'))
        self.assertEqual(r['display_rounding_residual'],D('.01'))
        self.assertEqual(r['reconciliation_residual'],0)
    def test_cost_owner_splitting_does_not_change_price(self):
        a=calculate(fractional_packet(('0.008',)))
        b=calculate(fractional_packet(('0.004','0.004')))
        self.assertEqual(a,b)
    def test_allowance_rounding_never_fed_back(self):
        p=fractional_packet(('1.39',));r=calculate(p)
        self.assertEqual(r['punch_cost_unrounded'],D('.0417'))
        self.assertEqual(r['risk_cost_unrounded'],D('.0139'))
        self.assertEqual(r['complete_estimated_cost'],D('1.4456'))
        self.assertEqual(r['minimum_pre_fee_sell'],D('2.23'))
    def test_12_decimals_preserved_13_rejected(self):
        r=calculate(fractional_packet(('0.123456789012',)))
        self.assertTrue(r['arithmetic_available'],r)
        self.assertEqual(r['pre_allowance_cost'],D('0.123456789012'))
        r=calculate(fractional_packet(('0.1234567890123',)))
        self.assertFalse(r['arithmetic_available'])
    def test_ambient_context_does_not_change_result(self):
        p=fractional_packet(('12345.123456789012','0.000000000001'))
        expected=calculate(p)
        with localcontext() as c:
            c.prec=6
            self.assertEqual(calculate(p),expected)
    def test_ambient_traps_and_rounding_do_not_leak(self):
        p=fractional_packet(('1.39',))
        expected=calculate(p)
        with localcontext() as c:
            c.prec=6
            c.rounding=ROUND_DOWN
            c.traps[Inexact]=True
            c.traps[Rounded]=True
            self.assertEqual(calculate(p),expected)
    def test_permutation_invariant(self):
        p=fractional_packet(('0.000000000001','12345.123456789012','0.005'))
        expected=calculate(p);p['cost_rows'].reverse()
        self.assertEqual(calculate(p),expected)
    def test_fractional_material_group_retained(self):
        p=fractional_packet(('0.004','0.004'),['material','material'])
        p['baseline_rows']=[dict(owner_key=str(i),kind='material_purchase',amount='0.004',source_ref='synthetic') for i in range(2)]
        p['expected_baseline_owners']=['0','1']
        r=calculate(p);self.assertTrue(r['arithmetic_available'],r)
        self.assertEqual(r['material_purchase_cost'],D('.008'))
        self.assertEqual(r['material_sell'],D('0.00')) # source-owned groups each rounded once
    def test_fractional_nonmaterial_sell_is_not_silently_rounded(self):
        p=fractional_packet();p['baseline_rows'][0]['amount']='0.004'
        self.assertFalse(calculate(p)['arithmetic_available'])
    def test_category_mapping_preserves_combined_cost(self):
        for kind in ('lodging_per_diem','consumables','freight','direct_charges'):
            self.assertTrue(calculate(fractional_packet(kinds=[kind,kind]))['arithmetic_available'])
    def test_transport_default_remains_held(self):
        r=pricing_cost_transport(collection())
        self.assertTrue(any('ROUNDING_BOUNDARY' in h for h in r['holds']))
        self.assertFalse(calculate(r)['arithmetic_available'])
    def test_new_transport_exact_and_not_admission(self):
        t=pricing_cost_transport(collection(),target_contract=PRICING_CONTRACT)
        self.assertEqual([r['amount'] for r in t['cost_rows']],['0.004','0.004'])
        self.assertFalse(any('ROUNDING_BOUNDARY' in h for h in t['holds']))
        self.assertFalse(t['cost_complete']);self.assertFalse(t['ownership_complete'])
        self.assertFalse(calculate(t)['arithmetic_available'])
        # Synthetic independent manifest/policy only. This does not clear real source holds.
        p=fractional_packet(kinds=['freight','freight']);p['cost_rows']=t['cost_rows']
        self.assertEqual(calculate(p)['complete_estimated_cost'],D('.00832'))
    def test_unknown_input_not_zero(self):
        p=fractional_packet();p['cost_rows'][0]['amount']=None
        self.assertFalse(calculate(p)['arithmetic_available'])
    def test_zero_preserves_explicit_reason_requirement(self):
        p=fractional_packet(('0','0.004'));self.assertFalse(calculate(p)['arithmetic_available'])
        p['cost_rows'][0]['zero_reason']='not needed synthetic';self.assertTrue(calculate(p)['arithmetic_available'])

if __name__=='__main__':unittest.main(verbosity=2)
