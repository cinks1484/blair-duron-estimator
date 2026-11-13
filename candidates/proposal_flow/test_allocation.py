import unittest,copy,random
from allocation import *

def fixture():
    def row(key,component,amount,ownership='shared',**kw):
        return dict(owner_key=key,source_ref='test:'+key,source_version='v1',component=component,amount=amount,ownership=ownership,**kw)
    return {'allocation_policy':POLICY,'flooring_types':[dict(type_id='a',label='LVT',scope_ref='scope1'),dict(type_id='b',label='Epoxy',scope_ref='scope2')],
      'reviewed_baseline_by_type':{'a':'8000.00','b':'5150.00'},'expected_owner_keys':['base-a','base-b','adj','ins','bond','tax'],
      'sell_components':[row('base-a','baseline_sell','8000.00','direct',type_id='a'),row('base-b','baseline_sell','5150.00','direct',type_id='b'),
       row('adj','project_adjustment','3465.39',weights={'a':'8000.00','b':'5150.00'}),row('ins','insurance','415.38',weights={'a':'8000.00','b':'5150.00'}),
       row('bond','bond','0.00',weights={'a':'8000.00','b':'5150.00'},zero_reason='Below applicable threshold'),row('tax','material_tax','83.38','direct',type_id='b')],
      'pricing_component_totals':dict(baseline_sell='13150.00',project_adjustment='3465.39',insurance='415.38',bond='0.00',material_tax='83.38'),
      'customer_total':'17114.15'}

class AllocationTests(unittest.TestCase):
    def test_exact_total_and_owner_preservation(self):
        p=fixture();r=allocate(p);self.assertEqual(sum(cents(x['all_inclusive_amount']) for x in r['type_prices']),1711415)
        self.assertEqual({x['owner_key'] for x in r['internal_allocation_trace']},set(p['expected_owner_keys']))
        for row in r['internal_allocation_trace']:self.assertEqual(sum(cents(v) for v in row['allocations'].values()),cents(row['amount']))
        self.assertFalse(r['release_allowed'])
    def test_permutation_invariant(self):
        p=fixture();r=allocate(p);p['sell_components'].reverse();p['flooring_types'].reverse()
        self.assertEqual(r['type_prices'],allocate(p)['type_prices'])
    def test_one_penny_tie_stable_id(self):
        p=fixture();row=p['sell_components'][2];row['amount']='0.01';row['weights']={'b':'8000.00','a':'8000.00'}
        p['sell_components'][1]['amount']='8000.00';p['reviewed_baseline_by_type']['b']='8000.00'
        for shared in p['sell_components'][3:5]:shared['weights']['b']='8000.00'
        p['pricing_component_totals']['baseline_sell']='16000.00'
        p['pricing_component_totals']['project_adjustment']='0.01';p['customer_total']='16498.77'
        r=allocate(p);self.assertEqual(r['internal_allocation_trace'][2]['allocations'],{'a':'0.01','b':'0.00'})
    def test_direct_tax_not_spread(self):
        r=allocate(fixture());self.assertEqual(r['internal_allocation_trace'][-1]['allocations'],{'b':'83.38'})
    def test_shared_tax_held(self):
        p=fixture();p['sell_components'][-1].update(ownership='shared',weights={'a':'1.00','b':'1.00'});del p['sell_components'][-1]['type_id']
        with self.assertRaisesRegex(Hold,'TAX_REQUIRES'):allocate(p)
    def test_missing_scope_held(self):
        p=fixture();del p['flooring_types'][0]['scope_ref']
        with self.assertRaisesRegex(Hold,'UNSPECIFIED_SCOPE'):allocate(p)
    def test_missing_owner_held(self):
        p=fixture();p['expected_owner_keys'].append('missing')
        with self.assertRaisesRegex(Hold,'MANIFEST'):allocate(p)
    def test_duplicate_owner_held(self):
        p=fixture();p['sell_components'].append(p['sell_components'][0])
        with self.assertRaisesRegex(Hold,'DUPLICATE'):allocate(p)
    def test_boundary_mismatch_held(self):
        p=fixture();p['pricing_component_totals']['insurance']='415.39'
        with self.assertRaisesRegex(Hold,'BOUNDARY'):allocate(p)
    def test_customer_mismatch_held(self):
        p=fixture();p['customer_total']='17114.14'
        with self.assertRaisesRegex(Hold,'TOTAL'):allocate(p)
    def test_zero_weights_held(self):
        p=fixture();p['sell_components'][2]['weights']={'a':'0.00'}
        with self.assertRaisesRegex(Hold,'WEIGHT_BASELINE_MISMATCH'):allocate(p)
    def test_zero_weight_gets_nothing(self):
        p=fixture();p['sell_components'][0].update(amount='0.00',zero_reason='Explicit synthetic zero')
        p['reviewed_baseline_by_type']['a']='0.00'
        for row in p['sell_components'][2:5]:row['weights']['a']='0.00'
        p['pricing_component_totals']['baseline_sell']='5150.00';p['customer_total']='9114.15'
        self.assertEqual(allocate(p)['internal_allocation_trace'][2]['allocations']['a'],'0.00')
    def test_unknown_eligible_type_held(self):
        p=fixture();p['sell_components'][2]['weights']={'unknown':'1.00'}
        with self.assertRaisesRegex(Hold,'ELIGIBILITY'):allocate(p)
    def test_negative_or_fractional_cent_held(self):
        for value in ['-1','NaN','0.001',1.0,True]:
            p=fixture();p['sell_components'][2]['weights']['a']=value
            with self.assertRaises(Hold):allocate(p)
    def test_unknown_component_held(self):
        p=fixture();p['sell_components'][0]['component']='internal_cost'
        with self.assertRaisesRegex(Hold,'BOUNDARY'):allocate(p)
    def test_allocation_saved_customer_projection(self):
        import tempfile,json
        from proposal_flow import Store
        allocation=allocate(fixture())
        p={'deal_id':'TEST-DEAL','customer':'Test Customer','project':'Allocation integration',
           'policy_version':'test-policy','source_versions':{'fixture':'v1'},'flooring_type_count':2,
           'total':allocation['customer_total'],'internal_allocation_trace':allocation['internal_allocation_trace'],'scopes':[]}
        for row in allocation['type_prices']:
            p['scopes'].append({'scope_id':'scope-'+row['type_id'],'flooring_type_id':row['type_id'],
                'flooring_type':row['flooring_type'],'description':'Synthetic included scope',
                'inclusions':['Specified installation'],'exclusions':['Unspecified additional work'],
                'all_inclusive_amount':row['all_inclusive_amount']})
        with tempfile.TemporaryDirectory() as directory:
            store=Store(directory+'/test.db');store.save('TEST',0,p,'save')
            store.review('TEST',1,store.dependencies(p),'test-reviewer')
            store.db.close();store=Store(directory+'/test.db')
            public=store.preview('TEST',1,store.dependencies(p));store.db.close()
        self.assertEqual(public['total'],'17114.15')
        self.assertNotIn('internal_allocation_trace',json.dumps(public));self.assertNotIn('source_ref',json.dumps(public))
        self.assertEqual(sum(cents(x['all_inclusive_amount']) for x in public['lines']),1711415)
    def test_arbitrary_weights_rejected(self):
        p=fixture();p['sell_components'][2]['weights']={'a':'1.00','b':'999.00'}
        with self.assertRaisesRegex(Hold,'WEIGHT_BASELINE_MISMATCH'):allocate(p)
    def test_forged_baseline_manifest_rejected(self):
        p=fixture();p['reviewed_baseline_by_type']={'a':'1.00','b':'999.00'}
        for row in p['sell_components'][2:5]:row['weights']={'a':'1.00','b':'999.00'}
        with self.assertRaisesRegex(Hold,'BASELINE_MANIFEST_MISMATCH'):allocate(p)
    def test_missing_baseline_manifest_rejected(self):
        p=fixture();del p['reviewed_baseline_by_type']
        with self.assertRaisesRegex(Hold,'MISSING_REVIEWED_BASELINE'):allocate(p)
    def test_decimal_context_isolation(self):
        from decimal import localcontext,Inexact,Rounded
        expected=allocate(fixture())
        with localcontext() as ctx:
            ctx.prec=4;ctx.traps[Inexact]=True;ctx.traps[Rounded]=True
            self.assertEqual(allocate(fixture()),expected)
            self.assertEqual(cents('100000000.00'),10000000000)
            self.assertEqual(money(10000000000),'100000000.00')
            with self.assertRaises(Hold):cents('100000000.01')
    def test_noncanonical_money_held(self):
        for value in ['1e3','+1.00',' 1.00','1.000','1,000.00']:
            with self.assertRaises(Hold):cents(value)
    def test_randomized_penny_reconciliation(self):
        rng=random.Random(15)
        for _ in range(200):
            p=fixture();amount=rng.randrange(1,100000);a=rng.randrange(1,10000);b=rng.randrange(1,10000)
            p['sell_components'][0]['amount']=money(a);p['sell_components'][1]['amount']=money(b)
            p['reviewed_baseline_by_type']={'a':money(a),'b':money(b)}
            for shared in p['sell_components'][2:5]:shared['weights']={'a':money(a),'b':money(b)}
            p['sell_components'][2]['amount']=money(amount)
            p['pricing_component_totals']['baseline_sell']=money(a+b)
            p['pricing_component_totals']['project_adjustment']=money(amount);p['customer_total']=money(a+b+49876+amount)
            row=allocate(p)['internal_allocation_trace'][2]
            self.assertEqual(sum(cents(v) for v in row['allocations'].values()),amount)
            for key,w in [('a',a),('b',b)]:self.assertLessEqual(abs(cents(row['allocations'][key])*(a+b)-amount*w),a+b)
if __name__=='__main__':unittest.main()
