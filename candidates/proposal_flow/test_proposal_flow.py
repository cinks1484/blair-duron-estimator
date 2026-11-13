import unittest, copy, tempfile, sys, json
from pathlib import Path
from proposal_flow import *

def fixture():
    return {'deal_id':'SYNTHETIC-DEAL','customer':'Test Customer','project':'Two-type test job','policy_version':'test-policy','source_versions':{'catalog':'v1','legacy':'v2'},'flooring_type_count':2,'total':'17114.15','internal':{'labor_rate':'PRIVATE_RATE','risk_reason':'PRIVATE_REASON'},'scopes':[
        {'scope_id':'1','flooring_type_id':'lvt','flooring_type':'LVT','description':'Office installation','inclusions':['Specified flooring, preparation and installation'],'exclusions':['Unidentified hazardous materials'],'all_inclusive_amount':'5000.00','private_cost':'PRIVATE_COST'},
        {'scope_id':'2','flooring_type_id':'lvt','flooring_type':'LVT','description':'Corridor installation','inclusions':['Specified flooring and installation'],'exclusions':['Structural slab repair'],'all_inclusive_amount':'3000.00'},
        {'scope_id':'3','flooring_type_id':'epoxy','flooring_type':'Epoxy coating','description':'Service area coating','inclusions':['Specified preparation and coating system'],'exclusions':['Moisture mitigation unless expressly included'],'all_inclusive_amount':'9114.15'}]}

class Tests(unittest.TestCase):
    def setUp(self): self.tmp=tempfile.TemporaryDirectory();self.path=self.tmp.name+'/test.db';self.s=Store(self.path);self.p=fixture()
    def tearDown(self): self.s.db.close();self.tmp.cleanup()
    def save(self):return self.s.save('EST-TEST',0,self.p,'save-1')
    def preview(self):self.save();self.s.review('EST-TEST',1,self.s.dependencies(self.p),'test-reviewer');return self.s.preview('EST-TEST',1,self.s.dependencies(self.p))
    def test_reopen(self):
        a=self.save();other=Store(self.path);self.assertEqual(a,other.load('EST-TEST'));other.db.close()
    def test_idempotent_retry(self):self.assertEqual(self.save(),self.save())
    def test_key_payload_mismatch(self):
        self.save();self.p['project']='Changed'
        with self.assertRaisesRegex(Hold,'KEY_REUSED'):self.save()
    def test_concurrent_editor(self):
        self.save();other=Store(self.path)
        with self.assertRaisesRegex(Hold,'STALE_WRITE'):other.save('EST-TEST',0,self.p,'other-key')
        other.db.close()
    def test_deal_immutable(self):
        self.save();self.p['deal_id']='other'
        with self.assertRaisesRegex(Hold,'IMMUTABLE_DEAL'):self.s.save('EST-TEST',1,self.p,'save-2')
    def test_group_and_private_allowlist(self):
        out=self.preview();self.assertEqual(len(out['lines']),2);self.assertEqual(out['lines'][1]['all_inclusive_amount'],'8000.00');self.assertEqual(sum(cents(l['all_inclusive_amount']) for l in out['lines']),1711415)
        text=json.dumps(out)
        for secret in ['PRIVATE','labor_rate','private_cost','risk_reason','policy_version','source_versions']:self.assertNotIn(secret,text)
        self.assertFalse(out['release_allowed'])
    def test_unreviewed(self):
        self.save()
        with self.assertRaisesRegex(Hold,'NOT_REVIEWED'):self.s.preview('EST-TEST',1,self.s.dependencies(self.p))
    def test_revision_invalidates(self):
        self.preview();self.p['project']='Revision';self.s.save('EST-TEST',1,self.p,'save-2')
        with self.assertRaisesRegex(Hold,'STALE_EXPORT'):self.s.preview('EST-TEST',1,self.s.dependencies(self.p))
        with self.assertRaisesRegex(Hold,'NOT_REVIEWED'):self.s.preview('EST-TEST',2,self.s.dependencies(self.p))
        self.assertEqual(self.s.load('EST-TEST',1)['packet']['project'],'Two-type test job')
    def test_source_change(self):
        self.preview();deps=self.s.dependencies(self.p);deps['sources']['catalog']='v3'
        with self.assertRaisesRegex(Hold,'STALE_DEPENDENCIES'):self.s.preview('EST-TEST',1,deps)
    def test_policy_change(self):
        self.preview();deps=self.s.dependencies(self.p);deps['policy']='new'
        with self.assertRaisesRegex(Hold,'STALE_DEPENDENCIES'):self.s.preview('EST-TEST',1,deps)
    def test_duplicate_scope(self):
        self.p['scopes'][1]['scope_id']='1'
        with self.assertRaisesRegex(Hold,'DUPLICATE_SCOPE'):self.save()
    def test_total_mismatch(self):
        self.p['total']='1.00'
        with self.assertRaisesRegex(Hold,'RECONCILIATION'):self.save()
    def test_amount_validation(self):
        for amount in ['NaN','Infinity','-1','0.001',1.0,True,None]:
            self.p=fixture();self.p['scopes'][0]['all_inclusive_amount']=amount
            with self.assertRaises(Hold):self.save()
    def test_missing_scope_terms(self):
        self.p['scopes'][0]['exclusions']=[]
        with self.assertRaisesRegex(Hold,'MISSING_exclusions'):self.save()
    def test_type_count(self):
        self.p['flooring_type_count']=3
        with self.assertRaisesRegex(Hold,'TYPE_COUNT'):self.save()
    def test_logo_and_escaping(self):
        self.p['project']='<script>alert(1)</script>';out=self.preview()
        with self.assertRaisesRegex(Hold,'LOGO'):render_html(out,'https://remote/logo.png')
        import base64
        logo='data:image/png;base64,'+base64.b64encode(b'\x89PNG\r\n\x1a\nTEST_ONLY').decode()
        rendered=render_html(out,logo);self.assertNotIn('<script>',rendered);self.assertIn('&lt;script&gt;',rendered);self.assertNotIn('PRIVATE',rendered)
    def test_preview_serializes_interleaved_save(self):
        self.preview()
        other=Store(self.path);other.db.execute('PRAGMA busy_timeout=0')
        original=self.s.load;observed=[]
        def interleave(*args,**kwargs):
            result=original(*args,**kwargs)
            p=fixture();p['project']='Concurrent revision'
            with self.assertRaisesRegex(sqlite3.OperationalError,'locked'):
                other.save('EST-TEST',1,p,'concurrent-save')
            observed.append(True)
            return result
        self.s.load=interleave
        out=self.s.preview('EST-TEST',1,self.s.dependencies(self.p))
        self.s.load=original
        self.assertTrue(observed);self.assertEqual(out['project'],'Two-type test job')
        p=fixture();p['project']='Concurrent revision'
        other.save('EST-TEST',1,p,'concurrent-save')
        with self.assertRaisesRegex(Hold,'STALE_EXPORT'):
            self.s.preview('EST-TEST',1,self.s.dependencies(self.p))
        other.db.close()
    def test_review_serializes_interleaved_save(self):
        self.save();other=Store(self.path);other.db.execute('PRAGMA busy_timeout=0')
        original=self.s.load;observed=[]
        def interleave(*args,**kwargs):
            result=original(*args,**kwargs)
            with self.assertRaisesRegex(sqlite3.OperationalError,'locked'):
                other.save('EST-TEST',1,fixture(),'concurrent-save')
            observed.append(True);return result
        self.s.load=interleave
        self.s.review('EST-TEST',1,self.s.dependencies(self.p),'test-reviewer')
        self.s.load=original;self.assertTrue(observed)
        other.save('EST-TEST',1,fixture(),'concurrent-save')
        with self.assertRaisesRegex(Hold,'NOT_REVIEWED'):
            self.s.preview('EST-TEST',2,self.s.dependencies(self.p))
        other.db.close()
    def test_failed_preview_releases_transaction(self):
        self.save()
        with self.assertRaises(Hold):self.s.preview('EST-TEST',1,self.s.dependencies(self.p))
        self.assertFalse(self.s.db.in_transaction)
        self.s.review('EST-TEST',1,self.s.dependencies(self.p),'test-reviewer')
        self.assertFalse(self.s.db.in_transaction)
    def test_other_trade_warning(self):
        import base64
        logo='data:image/png;base64,'+base64.b64encode(b'\x89PNG\r\n\x1a\nTEST_ONLY').decode()
        self.assertIn('interrupted by other trades',render_html(self.preview(),logo))
    def queue(self):
        self.preview()
        return self.s.enqueue_draft('EST-TEST',1,self.s.dependencies(self.p))
    def test_outbox_idempotency_and_private_envelope(self):
        item=self.queue();again=self.s.enqueue_draft('EST-TEST',1,self.s.dependencies(self.p))
        self.assertEqual(item,again);self.assertFalse(item['publishable'])
        self.assertEqual(item['private_envelope']['revision'],1)
        public=json.loads(self.s.db.execute('SELECT public FROM outbox').fetchone()[0])
        for key in ['revision_hash','dependencies','estimate_id','private_envelope']:self.assertNotIn(key,json.dumps(public))
    def test_save_cancels_pending_artifact(self):
        item=self.queue();self.p['project']='Revision 2';self.s.save('EST-TEST',1,self.p,'save-2')
        self.assertEqual(self.s.db.execute('SELECT state FROM outbox').fetchone()[0],'cancelled_stale')
        result=self.s.dispatch_test(item['artifact_id'],self.s.dependencies(self.p))
        self.assertEqual(result['state'],'cancelled_stale');self.assertFalse(result['publishable'])
    def test_dependency_change_cancels_at_dispatch(self):
        item=self.queue();deps=self.s.dependencies(self.p);deps['policy']='new-policy'
        result=self.s.dispatch_test(item['artifact_id'],deps)
        self.assertEqual(result['state'],'cancelled_stale');self.assertFalse(result['publishable'])
    def test_dispatch_tampered_public_cancels(self):
        item=self.queue();self.s.db.execute("UPDATE outbox SET public='{}'")
        self.assertEqual(self.s.dispatch_test(item['artifact_id'],self.s.dependencies(self.p))['state'],'cancelled_stale')
    def test_dispatch_once_and_no_release_capability(self):
        item=self.queue();a=self.s.dispatch_test(item['artifact_id'],self.s.dependencies(self.p))
        b=self.s.dispatch_test(item['artifact_id'],self.s.dependencies(self.p))
        self.assertEqual(a,b);self.assertEqual(a['state'],'dispatched_test')
        self.assertFalse(a['external_send_performed']);self.assertFalse(a['publishable']);self.assertFalse(a['release_allowed'])
    def test_old_revision_cannot_enqueue_after_commit(self):
        self.preview();self.s.save('EST-TEST',1,self.p,'save-2')
        with self.assertRaisesRegex(Hold,'STALE_EXPORT'):
            self.s.enqueue_draft('EST-TEST',1,self.s.dependencies(self.p))
    def test_dispatch_interleaved_revision_cannot_commit(self):
        item=self.queue();other=Store(self.path);other.db.execute('PRAGMA busy_timeout=0')
        original=self.s._preview;observed=[]
        def interleave(*args):
            result=original(*args)
            with self.assertRaisesRegex(sqlite3.OperationalError,'locked'):
                other.save('EST-TEST',1,fixture(),'during-dispatch')
            observed.append(True);return result
        self.s._preview=interleave
        result=self.s.dispatch_test(item['artifact_id'],self.s.dependencies(self.p))
        self.s._preview=original;self.assertTrue(observed)
        self.assertEqual(result['state'],'dispatched_test');self.assertFalse(result['publishable'])
        other.db.close()
    def test_pricing_to_saved_projection(self):
        sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'pricing'))
        from pricing_rules import calculate
        from test_pricing_rules import fixture as price_fixture
        result=calculate(price_fixture());self.assertTrue(result['arithmetic_available']);self.assertEqual(str(result['customer_total_with_material_tax']),self.p['total'])
        self.assertEqual(self.preview()['total'],str(result['customer_total_with_material_tax']))
if __name__=='__main__':unittest.main()
