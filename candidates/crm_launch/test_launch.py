import unittest
from launch import launch_url, prefill, validate_binding
D='6684065000000000001'; J='6684065000000000002'
class LaunchTests(unittest.TestCase):
    def setUp(self): self.deal={'id':D,'Deal_Name':'A & B / Q?','Job':{'id':J}}
    def test_url_contains_identity_only(self):
        u=launch_url(D); self.assertIn('CRM_Deal_ID='+D,u); self.assertNotIn('Title',u)
    def test_mapping_and_job_identity(self):
        x=prefill(D,self.deal,authorized=True); self.assertEqual(x['Job_ID'],J); self.assertEqual(x['Estimate_Title'],'A & B / Q?')
    def test_no_financial_or_address_prefill(self):
        x=prefill(D,{**self.deal,'Amount':999,'Billing_Street':'wrong'},authorized=True)
        self.assertNotIn('Amount',x); self.assertNotIn('Job_Site_Address',x)
    def test_ids_not_numbers(self):
        for v in (int(D),float(D),None,'',D+'&x=y','../Deals'):
            with self.assertRaises(ValueError): launch_url(v)
    def test_wrong_record(self):
        with self.assertRaises(ValueError): prefill(D,{'id':J},authorized=True)
    def test_access_required(self):
        with self.assertRaises(PermissionError): prefill(D,self.deal,authorized=False)
    def test_blank_name(self):
        with self.assertRaises(ValueError): prefill(D,{'id':D,'Deal_Name':' '},authorized=True)
    def test_no_job_is_not_fabricated(self):
        x=prefill(D,{'id':D,'Deal_Name':'Test'},authorized=True); self.assertNotIn('Job_ID',x)
    def test_job_name_not_identifier(self):
        with self.assertRaises(ValueError): prefill(D,{**self.deal,'Job':{'name':'Job123'}},authorized=True)
    def test_binding_tamper(self):
        with self.assertRaises(ValueError): validate_binding({'CRM_Deal_ID':J},{'CRM_Deal_ID':D,'Job_ID':J},self.deal,authorized=True)
    def test_job_tamper(self):
        with self.assertRaises(ValueError): validate_binding(None,{'CRM_Deal_ID':D,'Job_ID':D},self.deal,authorized=True)
    def test_valid_binding(self):
        self.assertEqual(validate_binding({'CRM_Deal_ID':D},{'CRM_Deal_ID':D,'Job_ID':J},self.deal,authorized=True)['CRM_Deal_ID'],D)
if __name__=='__main__': unittest.main()
