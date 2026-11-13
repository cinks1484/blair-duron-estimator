import unittest
from staffing_bridge import *
class Tests(unittest.TestCase):
 def source(self):
  return dict(qualified=True,reference='SYNTHETIC TEST ONLY',version='fixture',hours_basis='technician_hours',unit='SF',tech_hours_per_unit='.1',min_quantity=1,max_quantity=10000,max_parallel_technicians=10,min_technicians=1)
 def job(self):
  return dict(quantity=600,unit='SF',net_active_hours_per_day=10,site_capacity_reviewed=True,site_capacity_reference='SYNTHETIC',gc_window_known=True,gc_production_days=1,gc_window_excludes_cure_and_access_blocks=True)
 def test_pe_pm(self):
  for revenue,pe,pm in [(0,0,0),(25500,.255,0),(100000,1,0),(150000,1,.125),(200000,1,.25),(500000,1,1),(900000,1,1)]:
   self.assertEqual(management_fractions(revenue),dict(project_engineer=Decimal(str(pe)),project_manager=Decimal(str(pm))))
 def test_rates(self): self.assertEqual(burdened_rates()['technician'],'63.80')
 def test_second_crew(self):
  p=plan(self.source(),self.job());self.assertEqual((p['technician_count'],p['foreman_count']),(6,2)); self.assertEqual(p['role_hours']['foreman'],'20.0')
 def test_five_techs(self):
  j=self.job();j['quantity']=500;self.assertEqual(plan(self.source(),j)['crew_count'],1)
 def test_capacity(self):
  j=self.job();j['quantity']=1100;self.assertIn('required_technicians_exceed_verified_capacity',plan(self.source(),j)['holds'])
 def test_mixed_people(self):
  s=self.source();s['hours_basis']='person_hours';self.assertIsNone(plan(s,self.job())['tech_hours'])
 def test_unqualified(self):
  s=self.source();s['qualified']=False;self.assertEqual(plan(s,self.job())['status'],'held')
 def test_gc_unknown(self):
  j=self.job();j['gc_window_known']=False;self.assertEqual(plan(self.source(),j)['technician_count'],10)
 def test_no_estimator_override(self):
  j=self.job();j['crew_override']=4;self.assertEqual(plan(self.source(),j)['status'],'held')
 def test_invalid_numbers(self):
  for value in [None,True,'NaN','Infinity',-1,0]:
   j=self.job();j['quantity']=value;self.assertEqual(plan(self.source(),j)['status'],'held')
 def test_cure_not_assumed(self):
  j=self.job();j['gc_window_excludes_cure_and_access_blocks']=False;self.assertEqual(plan(self.source(),j)['status'],'held')
 def test_revenue_not_assumed(self):
  p=management_cost(150000,50);self.assertEqual(p['status'],'held');self.assertIsNone(p['complete_cost']);self.assertEqual(p['role_hours']['project_engineer'],'50');self.assertEqual(p['role_hours']['project_manager'],'6.250')
 def test_explicit_management_preview(self):
  p=management_cost(150000,50,revenue_basis_resolved=True,assistant_superintendent_fraction=.2,superintendent_fraction=0)
  self.assertEqual(p['status'],'straight_time_preview');self.assertFalse(p['final_quote_ready'])
if __name__=='__main__':unittest.main()
