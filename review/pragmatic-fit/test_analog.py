"""Native topology behavioral simulation -- not hardware verification. In particular the fast step delay is an explicit stimulus assumption."""
import unittest
from limits import trace,static,BIAS
from safety import pack
# base no motor boot demand, then physical core-edge then physical motion-edge. No Linux command can clock either latch.
boot=[(2,0,0,False,False,11)]*400+[(2,0,0,False,True,11)]*5+[(3,.5,.4,True,False,11)]*50+[(3,.5,.4,True,True,11)]*10+[(3,.5,.4,True,False,11)]*50
class Native(unittest.TestCase):
 def test_installed_limits(self):
    d=static();self.assertLess(d['early_whole_pack_upper_A'],7.);self.assertLess(d['fast_whole_pack_upper_A'],8.);self.assertLess(d['worst_threshold_decay_at_whole_7A_s'],.1);self.assertLess(d['early_run_A'][0],pack(6.905,1.4)-.020);self.assertGreater(d['early_run_A'][0],6.)
 def test_precedence_and_stale_arm(self):
    t=trace(boot+[(7.1,1.25,1.20,True,False,11)]*1000);self.assertEqual(t[len(boot)-1][:2],(True,True));self.assertTrue(any(a[2] for a in t));self.assertEqual(t[-1][:2],(True,False))
    # Even after the overcurrent is removed and EN cycles requested by the host, no motor until a new local edge. A held switch during fault isn't an edge either.
    for switched in [False,True]:
     seq=boot+[(4,.5,2.4,True,switched,11)]*100+[(3,.3,.2,False,switched,11)]*200+[(3,.3,.2,True,switched,11)]*200
     self.assertEqual(trace(seq)[-1][:2],(True,False))
 def test_supply_load_persistence(self):
    # Exercise a higher 12.6V source and a 10.45V low battery above model hard UV; 9.69V is deliberately NOT a continuous grant.
    for vin in [10.45,12.6]:
     power=pack(7.905,1.4,vin,.85);nom=trace(boot+[(power,1.4*12.25/(vin*.85),1.4,True,False,vin)]*1000)
     if vin<11:self.assertFalse(nom[-1][1]);
     else:self.assertTrue(nom[-1][1]) # actual counterexample: no 5V admission! Current-only interlock cannot infer a 7A rail limit.
    self.assertEqual(trace(boot+[(3,.5,.4,True,False,9.69)]*200)[-1][:2],(False,False))
    saved=trace(boot+[(7.25,0,0,True,False,11)]*1200);self.assertIn((True,False),[a[:2] for a in saved[len(boot):]]);self.assertEqual(saved[-1][:2],(False,False))
    fast=trace(boot+[(9,0,0,True,False,11)]*20);self.assertEqual(fast[-1][:2],(False,False));self.assertTrue(fast[len(boot)][3]);self.assertEqual(trace(boot+[(9,0,0,True,False,11)]*20+[(2,0,0,True,False,11)]*1500)[-1][:2],(False,False))
 def test_held_manual_no_restart(self):
    t=trace(boot[:-50]+[(9,.2,1,True,True,11)]*30+[(2,0,.1,True,True,12.4)]*300);self.assertEqual(t[-1][:2],(False,False))
if __name__=='__main__':unittest.main()
