"""Combined board logic and explicit negative service claims. No hardware, shipping policy, ADC data or qualified step ceiling inferred."""
import unittest
from budget import loads,rms
from limits import trace,static
from safety import motor_corner
from test_analog import boot
class Joint(unittest.TestCase):
 def test_whole_allocation(self):
  for host,core,a,b in [(.85,3.65,2.5,3),(3.561,.939,2.5,3),(3.561,3.439,1.4,2)]:
   s,p=[loads(host,core,m)['J201_A']for m in (a,b)];self.assertLess(s,7);self.assertLess(p,8);self.assertLess(rms(s,p),7)
  self.assertGreater(loads(3.561,3.439,2.5)['J201_A'],8);self.assertGreater(rms(7.,8.),7);self.assertAlmostEqual(rms((426/9)**.5,8),7)
 def test_low_threshold_not_entitlement(self):
  for host,core,m in [(.85,3.65,2.5),(3.561,3.439,1.4)]:self.assertGreater(loads(host,core,m)['R934_A'],static()['early_run_A'][0]);
  self.assertLess(motor_corner()[1],2.)
 def test_hidden_load_on_split_rail(self):
  # Entire 7.905 A, including both fully loaded hosts. A *passing* analog permission is a failing admission design. Core-only sensing would miss 3.561 A, pack-only fixed threshold is not a substitute.
  e=loads(3.561,4.344,1.40,12.60);self.assertLess(e['R934_A'],static()['early_run_A'][0]);seq=boot+[(e['J201_A'],e['motor_in_A'],1.4,True,False,12.6)]*1500;self.assertEqual(trace(seq)[-1][:2],(True,True))
 def test_settled_double_fault_is_not_a_pulse(self):
  e=loads(5.205,3.439,2);self.assertGreater(e['J201_A'],8.7);self.assertGreater(e['R934_A'],static()['fast_run_A'][1]);stuck=boot+[(e['J201_A'],0.,2.,True,False,11)]*1200;self.assertEqual(trace(stuck)[-1][:2],(False,False));self.assertTrue(trace(stuck)[len(boot)][3]); # comparator has crossed; no instantaneous current cap asserted.
