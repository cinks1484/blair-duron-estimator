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
if __name__=='__main__': unittest.main(verbosity=2)
