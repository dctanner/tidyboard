import unittest,math
from safety import *
class T(unittest.TestCase):
 def armed(self):
    g=Oracle();s=Sample(.01,.10,.01)
    for _ in range(501):g.step(s,host=False)
    self.assertTrue(g.step(s,host=False,switch=True)['main']);self.assertFalse(g.step(s)['motor']);self.assertTrue(g.step(s,switch=True)['motor']);g.step(s);return g
 def test_actual_analog(self):
    lo,hi=motor_corner(); self.assertTrue(1.4<lo<1.42<1.48<hi<1.5)
    # Only if inlet/regulation/efficiency/aux conditions hold. No mobile setting in the fitted BOM.
    self.assertLess(pack(7.,hi),7);self.assertGreater(pack(7.,2.5),8)
 def test_cannot_infer(self):
    a,b=inference_counterexample();self.assertLess(a,4.5);self.assertGreater(b,4.5)
 def test_5V_guards(self):
    for p in (4.50,7.00):
      for i in range(3001):
       raw=p-.15+i*.0001;h=five_envelope(raw)
       if h<=p:self.assertLess(raw,p)
      self.assertGreater(five_envelope(p-.01),p)
    g=self.armed();self.assertFalse(g.step(Sample(4.56,5.0,1.0))['mobile']);self.assertTrue(g.step(Sample(4.56,5.0,1.0))['motor']);self.assertFalse(g.step(Sample(4.56,5.0,2.0))['motor'])
    g=self.armed();self.assertFalse(g.step(Sample(7.08,3.0,.03))['motor'])
    g=self.armed();self.assertFalse(g.step(Sample(4.,5.,2.,grant_mobile=False))['motor'])
    self.assertEqual(five_envelope(.1,temp=61),float('inf'));self.assertEqual(five_envelope(.1,stale=True),float('inf'))
 def test_fault_and_reset(self):
    for s in (Sample(.1,6.,3.1),Sample(.1,8.01,.1),Sample(.1,.1,.01,valid=False),Sample(.1,.1,.01,vin=9.69),Sample(.1,5.,.01,proof=False),Sample(float('nan'),.1,.01),Sample(3.,float('inf'),1.4)):
      g=self.armed();self.assertFalse(g.step(s)['motor']);q=Sample(.01,.1,.01)
      for i in range(600):self.assertFalse(g.step(q,host=bool(i%2),switch=True)['motor'])
      for _ in range(600):g.step(q,host=False,switch=True)
      self.assertTrue(g.mot_trip);g.step(q,host=False,switch=False);g.step(q,host=False,switch=True);self.assertFalse(g.mot_trip);self.assertFalse(g.armed)
 def test_supply_and_expansion(self):
    # Delivered at full hot corner, then requested loads exceed supply/expansion. Do not lower USB before motor.
    for V in (9.70,10,11,12.6):
      for eta in (.85,.9,.98):
       p=pack(6.905,1.4,V,eta);g=self.armed();self.assertTrue(g.step(Sample(6.905,p,1.4,vin=V))['motor']);self.assertFalse(g.step(Sample(7.905,pack(7.905,1.4,V,eta),1.4,vin=V))['motor'])
 def test_recovery_and_rms(self):
    g=self.armed();off=Sample(.01,.1,.01);steady=Sample(4.4,6.67,2.5);pk=Sample(4.4,7.41,3)
    for _ in range(10000):self.assertTrue(g.step(steady)['motor'])
    for i in range(950):self.assertTrue(g.step(pk,slot=True)['peak'])
    for i in range(9150):self.assertFalse(g.step(steady,slot=True)['peak'])
    self.assertTrue(g.step(pk,slot=True)['peak']);self.assertLess(g.ss,10000*7000**2)
    # Baseline at exactly 7 A cannot take *any* 8 A interval in that full moving window.
    g=self.armed()
    for _ in range(10000):self.assertTrue(g.step(Sample(4.2,7.,1.0))['main'])
    self.assertFalse(g.step(Sample(4.2,8.,1.0),slot=True)['main'])
    g=self.armed();self.assertFalse(g.step(Sample(4.2,7.01,1.0))['main']);g=self.armed();self.assertFalse(g.step(Sample(4.2,8.01,1.0),slot=True)['main'])
if __name__=='__main__':unittest.main()
