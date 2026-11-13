import copy
import tempfile
import unittest
from pathlib import Path
from release_controls import *

class Controls(unittest.TestCase):
    def setUp(self):
        self.build = 'a' * 64
        self.evidence = {g: {'status': 'PASS', 'build_sha256': self.build,
            'environment': 'development', 'tested_at_utc': '2026-11-13T00:00:00Z',
            'evidence_ref': 'synthetic/test'} for g in REQUIRED_GATES}
        self.saved = {'status': 'Approved', 'version': 'synthetic-1', 'stale': False,
            'sell_total': '30.00', 'private_margin': 'PRIVATE_SENTINEL',
            'flooring_types': [{'id': 'a', 'sell_amount': '10.00', 'internal_cost': 'PRIVATE_SENTINEL',
              'public': {'flooring_type':'A','scope':'Scope A','inclusions':'Included','exclusions':'Excluded'}},
              {'id': 'b', 'sell_amount': '20.00', 'risk_notes': 'PRIVATE_SENTINEL',
              'public': {'flooring_type':'B','scope':'Scope B','inclusions':'Included','exclusions':'Excluded'}}]}
    def export(self):
        return client_projection(self.saved, authorized=True, expected_version='synthetic-1')
    def test_complete_gate(self): self.assertTrue(release_ready(self.evidence, self.build))
    def test_every_missing_gate_blocks(self):
        for g in REQUIRED_GATES:
            e=copy.deepcopy(self.evidence); del e[g]; self.assertFalse(release_ready(e,self.build))
    def test_stale_and_offline_gate_blocks(self):
        for field,value in [('status','NOT RUN'),('status','FAIL'),('build_sha256','b'*64),('environment','offline'),('evidence_ref',''),('tested_at_utc','')]:
            e=copy.deepcopy(self.evidence); e['permissions'][field]=value
            self.assertFalse(release_ready(e,self.build))
    def test_export_allowlist(self):
        result=self.export(); self.assertNotIn('PRIVATE_SENTINEL',json.dumps(result)); self.assertEqual(result['total'],'30.00')
    def test_authorization(self):
        for a in [False,None,'true',1]:
            with self.assertRaises(PermissionError): client_projection(self.saved,authorized=a,expected_version='synthetic-1')
    def test_stale_or_unapproved(self):
        for field,value in [('status','Draft'),('version','old'),('stale',True),('stale',None)]:
            s=copy.deepcopy(self.saved); s[field]=value
            with self.assertRaises(ValueError): client_projection(s,authorized=True,expected_version='synthetic-1')
    def test_duplicate_floor_and_total(self):
        self.saved['flooring_types'][1]['id']='a'
        with self.assertRaises(ValueError): self.export()
        self.saved['flooring_types'][1]['id']='b'; self.saved['sell_total']='31.00'
        with self.assertRaises(ValueError): self.export()
    def test_bad_amount(self):
        for a in ['NaN','Infinity','-1','1.001','bad']:
            self.saved['flooring_types'][0]['sell_amount']=a
            with self.assertRaises(ValueError): self.export()
    def test_unreviewed_extra_fields(self):
        self.saved['flooring_types'][0]['public']['internal_cost']='PRIVATE_SENTINEL'
        with self.assertRaises(ValueError): self.export()
    def test_backup_roundtrip_corruption_missing(self):
        with tempfile.TemporaryDirectory() as td:
            p=Path(td); (p/'code.txt').write_text('synthetic source'); (p/'data.json').write_text('{"id":"test"}')
            m=manifest(p,['code.txt','data.json']); self.assertTrue(verify_restore(p,m))
            (p/'code.txt').write_text('changed'); self.assertFalse(verify_restore(p,m))
            (p/'code.txt').unlink(); self.assertFalse(verify_restore(p,m))
    def test_backup_traversal_empty_duplicate_symlink(self):
        with tempfile.TemporaryDirectory() as td:
            p=Path(td); (p/'f').write_text('test'); (p/'link').symlink_to(p/'f')
            for paths in [[],['../f'],['/tmp/f'],['f','f'],['link']]:
                with self.assertRaises(ValueError): manifest(p,paths)

if __name__=='__main__': unittest.main()
