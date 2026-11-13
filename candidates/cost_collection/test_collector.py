import copy
import json
from pathlib import Path
import unittest
from collector import collect, CATEGORIES

def synthetic_snapshot():
    rows = {}
    for key, category, cost in [('mat-a','material','4000.00'),('mat-b','material','3183.70'),('lab-a','technician_regular_allowance','1000.00'),('lab-b','technician_regular_allowance','722.60')]:
        rows[key] = dict(owner_key=key, category=category, cost=cost,
            source_reference='SYNTHETIC TEST ONLY', source_fingerprint='synthetic-fixture',
            cost_resource_keys=[key+':resource'], covers=[key+':obligation'])
    return dict(estimate_id='SYNTHETIC-ESTIMATE', current_source_fingerprint='synthetic-capture',
        component_review_available=True, obligations=[],
        ledger=dict(holds=['HOLD_SYNTHETIC_INCOMPLETE'], known_cost_subtotal='8906.30', ledger_by_owner=rows))
class Tests(unittest.TestCase):
    def setUp(self):
        self.s = synthetic_snapshot()
        self.fp = self.s['current_source_fingerprint']
    def run_collection(self, rows=()):
        return collect(self.s, rows, self.fp)
    def row(self, category='freight', cost='123.45', key='job:freight_cost'):
        return dict(owner_key=key, category=category, cost=cost,
                    estimate_id=self.s['estimate_id'], collection_source_fingerprint=self.fp,
                    source_reference='SYNTHETIC TEST', source_fingerprint='fixture',
                    cost_resource_keys=[key+':resource'], covers=[key+':obligation'])
    def test_retained_baseline(self):
        r=self.run_collection(); self.assertEqual(r['known_cost_subtotal'],'8906.30')
        self.assertEqual(r['categories']['labor']['known_cost'],'1722.60')
    def test_missing_is_null(self):
        r=self.run_collection()
        for c in CATEGORIES[2:]: self.assertIsNone(r['categories'][c]['known_cost'])
    def test_candidate_collects_each_category(self):
        for c in CATEGORIES:
            r=self.run_collection([self.row(c)])
            self.assertEqual(r['known_cost_subtotal'],'9029.75')
    def test_repeated_owner_once(self):
        a=self.row(); self.assertEqual(self.run_collection([a,a])['known_cost_subtotal'],'9029.75')
    def test_conflicting_owner_removed(self):
        a=self.row(); b=dict(a,cost='999'); r=self.run_collection([a,b])
        self.assertEqual(r['known_cost_subtotal'],'8906.30')
        self.assertIn(a['owner_key'],r['rejected_owner_keys'])
    def test_duplicate_resource_both_removed(self):
        a=self.row(); b=dict(a,owner_key='other',covers=['other'])
        self.assertEqual(self.run_collection([a,b])['known_cost_subtotal'],'8906.30')
    def test_duplicate_coverage_both_removed(self):
        a=self.row(); b=dict(a,owner_key='other',cost_resource_keys=['other'])
        self.assertEqual(self.run_collection([a,b])['known_cost_subtotal'],'8906.30')
    def test_bad_costs_hold(self):
        for value in (None,True,'NaN','Infinity','-1','oops'):
            self.assertEqual(self.run_collection([self.row(cost=value)])['known_cost_subtotal'],'8906.30')
    def test_explicit_zero_retained(self):
        self.assertEqual(self.run_collection([self.row(cost='0')])['categories']['freight']['known_cost'],'0.00')
    def test_different_estimate_rejected(self):
        a=self.row(); a['estimate_id']='other'
        self.assertEqual(self.run_collection([a])['known_cost_subtotal'],'8906.30')
    def test_stale_candidate_rejected(self):
        a=self.row(); a['collection_source_fingerprint']='old'
        self.assertEqual(self.run_collection([a])['known_cost_subtotal'],'8906.30')
    def test_source_recheck_required(self):
        for fp in (None,'changed'):
            self.assertIn('HOLD_SOURCE_RECHECK',collect(self.s,final_source_fingerprint=fp)['holds'])
    def test_missing_evidence_rejected(self):
        a=self.row(); a['source_fingerprint']=''
        self.assertEqual(self.run_collection([a])['known_cost_subtotal'],'8906.30')
    def test_baseline_mismatch(self):
        self.s['ledger']['known_cost_subtotal']=0
        self.assertIn('HOLD_BASELINE_SUBTOTAL_RECONCILIATION',self.run_collection()['holds'])
    def test_no_release_even_all_categories(self):
        r=self.run_collection([self.row(c,key=c) for c in CATEGORIES])
        for key in ('quote_ready','approval_granted','release_allowed','records_written','live_verified'):
            self.assertIs(r[key],False)
        self.assertIsNone(r['complete_estimated_cost'])
    def test_pure_and_deterministic(self):
        before=copy.deepcopy(self.s); a=self.run_collection(); b=self.run_collection()
        self.assertEqual(a,b); self.assertEqual(before,self.s)
    def test_included_children_not_added(self):
        self.assertEqual(len(self.run_collection()['ledger_by_owner']),4)
    def test_owner_key_conflict_held(self):
        k=next(iter(self.s['ledger']['ledger_by_owner']))
        self.s['ledger']['ledger_by_owner'][k]['owner_key']='wrong'
        self.assertTrue(any('HOLD_OWNER_KEY_MISMATCH' in h for h in self.run_collection()['holds']))

class PrecisionAndBridge(unittest.TestCase):
    setUp = Tests.setUp
    row = Tests.row
    run_collection = Tests.run_collection
    def tiny(self):
        a=self.row(cost='0.004', key='tiny:a'); b=self.row(cost='0.004', key='tiny:b')
        self.s['ledger']['ledger_by_owner']={r['owner_key']:r for r in (a,b)}
        self.s['ledger']['known_cost_subtotal']='0.01'
        self.s['obligations']=[]
        return self.run_collection()
    def test_fractional_native_costs_preserved(self):
        r=self.tiny()
        self.assertEqual(r['known_cost_subtotal'],'0.01')
        self.assertEqual(r['known_cost_subtotal_unrounded'],'0.008')
        self.assertEqual(r['ledger_by_owner']['tiny:a']['cost'],'0.004')
        self.assertEqual(r['categories']['freight']['known_cost_unrounded'],'0.008')
        self.assertNotIn('HOLD_BASELINE_SUBTOTAL_RECONCILIATION',r['holds'])
    def test_pricing_rounding_boundary_held(self):
        from pricing_bridge import pricing_cost_transport
        r=pricing_cost_transport(self.tiny())
        self.assertEqual([x['amount'] for x in r['cost_rows']],['0.004','0.004'])
        self.assertTrue(any('APPROVED_ROUNDING_BOUNDARY' in h for h in r['holds']))
    def test_transport_never_self_certifies_scope(self):
        from pricing_bridge import pricing_cost_transport
        r=pricing_cost_transport(self.run_collection())
        self.assertIsNone(r['expected_cost_owners'])
        self.assertFalse(r['cost_complete'])
    def test_transport_maps_all_unambiguous_categories(self):
        from pricing_bridge import pricing_cost_transport, KIND_MAP
        r=pricing_cost_transport(self.run_collection([self.row(c,key=c) for c in KIND_MAP]))
        self.assertTrue(all(x['kind']==KIND_MAP[x['collection_category']] for x in r['cost_rows']))
        self.assertEqual(len({x['owner_key'] for x in r['cost_rows']}),len(r['cost_rows']))
    def test_combined_lodging_needs_source_split(self):
        from pricing_bridge import pricing_cost_transport
        a=self.row('lodging_per_diem')
        r=pricing_cost_transport(self.run_collection([a]))
        self.assertTrue(any('LODGING_PER_DIEM_SPLIT' in h for h in r['holds']))
        a['pricing_kind']='lodging'
        self.assertTrue(any(x['kind']=='lodging' for x in pricing_cost_transport(self.run_collection([a]))['cost_rows']))
    def test_foreign_scope_rejected(self):
        a=self.row(); a['scope_id']='foreign'
        self.assertIn('HOLD_CANDIDATE_SCOPE:'+a['owner_key'],self.run_collection([a])['holds'])
    def test_missing_cost_remains_held_through_bridge(self):
        from pricing_bridge import pricing_cost_transport
        r=pricing_cost_transport(self.run_collection([self.row(cost=None)]))
        self.assertTrue(any('HOLD_COST:' in h for h in r['holds']))
        self.assertFalse(r['cost_complete'])

class Hardening(unittest.TestCase):
    setUp = Tests.setUp
    row = Tests.row
    run_collection = Tests.run_collection
    def test_missing_optional_covers_normalized(self):
        from pricing_bridge import pricing_cost_transport
        a=self.row(); del a['covers']
        r=self.run_collection([a])
        self.assertEqual(r['ledger_by_owner'][a['owner_key']]['covers'],[])
        self.assertEqual(next(x for x in pricing_cost_transport(r)['cost_rows'] if x['owner_key']==a['owner_key'])['covers'],[])
    def test_extreme_numbers_hold_without_crash(self):
        for cost in ('1e100','100000001','1e-100','0.1234567890123'):
            r=self.run_collection([self.row(cost=cost)])
            self.assertIn('HOLD_COST:job:freight_cost',r['holds'])
            self.assertEqual(r['known_cost_subtotal'],'8906.30')
    def test_invalid_baseline_total_holds(self):
        self.s['ledger']['known_cost_subtotal']='1e100'
        self.assertIn('HOLD_BASELINE_SUBTOTAL_RECONCILIATION',self.run_collection()['holds'])
    def test_new_float_candidate_rejected(self):
        r=self.run_collection([self.row(cost=0.004)])
        self.assertIn('HOLD_COST:job:freight_cost',r['holds'])

class ExactTarget(unittest.TestCase):
    setUp = Tests.setUp
    row = Tests.row
    run_collection = Tests.run_collection
    def test_exact_opt_in_retains_category_and_precision(self):
        from pricing_bridge import pricing_cost_transport, EXACT_PRICING_CONTRACT
        a=self.row('freight',cost='0.004')
        t=pricing_cost_transport(self.run_collection([a]),target_contract=EXACT_PRICING_CONTRACT)
        r=next(r for r in t['cost_rows'] if r['owner_key']==a['owner_key'])
        self.assertEqual((r['kind'],r['amount']),('freight','0.004'))
        self.assertFalse(any('ROUNDING_BOUNDARY' in h for h in t['holds']))
        self.assertFalse(t['cost_complete']); self.assertIsNone(t['expected_cost_owners'])
    def test_exact_combined_lodging_no_invented_split(self):
        from pricing_bridge import pricing_cost_transport, EXACT_PRICING_CONTRACT
        t=pricing_cost_transport(self.run_collection([self.row('lodging_per_diem')]),target_contract=EXACT_PRICING_CONTRACT)
        self.assertTrue(any(r['kind']=='lodging_per_diem' for r in t['cost_rows']))
        self.assertFalse(any('LODGING_PER_DIEM_SPLIT' in h for h in t['holds']))
    def test_unknown_target_retains_old_hold(self):
        from pricing_bridge import pricing_cost_transport
        t=pricing_cost_transport(self.run_collection([self.row(cost='0.004')]),target_contract='unrecognized')
        self.assertTrue(any('ROUNDING_BOUNDARY' in h for h in t['holds']))
    def test_exact_target_preserves_source_holds(self):
        from pricing_bridge import pricing_cost_transport, EXACT_PRICING_CONTRACT
        c=collect(self.s)
        t=pricing_cost_transport(c,target_contract=EXACT_PRICING_CONTRACT)
        self.assertTrue(set(c['holds']).issubset(t['holds']))
        self.assertFalse(t['release_allowed'])

class ContextIsolation(unittest.TestCase):
    setUp = Tests.setUp
    row = Tests.row
    run_collection = Tests.run_collection
    def test_precision_and_traps_do_not_change_collection_or_transport(self):
        from decimal import localcontext, Inexact, Rounded
        from pricing_bridge import pricing_cost_transport, EXACT_PRICING_CONTRACT
        rows=[self.row(cost='12345.123456789012')]
        expected=self.run_collection(rows)
        expected_transport=pricing_cost_transport(expected,target_contract=EXACT_PRICING_CONTRACT)
        with localcontext() as ctx:
            ctx.prec=6; ctx.traps[Inexact]=True; ctx.traps[Rounded]=True
            actual=self.run_collection(rows)
            self.assertEqual(actual,expected)
            self.assertEqual(pricing_cost_transport(actual,target_contract=EXACT_PRICING_CONTRACT),expected_transport)
            self.assertEqual(pricing_cost_transport(actual),pricing_cost_transport(expected))
    def test_row_limit_holds(self):
        r=self.run_collection([self.row(key=str(i)) for i in range(1001)])
        self.assertIn('HOLD_OWNER_ROW_LIMIT',r['holds'])
        self.assertIsNone(r['known_cost_subtotal'])
        self.assertFalse(r['release_allowed'])

if __name__=='__main__': unittest.main(verbosity=2)
