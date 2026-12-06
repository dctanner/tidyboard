"""Offline design regression and unsafe negative controls. No hardware access."""
import csv
from dataclasses import replace
import hashlib
import json
from pathlib import Path
import unittest

import budget as b
from contract import Contract, Proof, State, pulse_only, pack_envelope, reverse_event

ROOT = Path(__file__).resolve().parents[3]
GOOD = Proof(True, True, True, True, True, True, True, discharged=True)


class Ledger(unittest.TestCase):
    def test_revision_witness(self):
        # If merged onto different CAD, STOP: rebind to actual solver/BOM, not an alias.
        board = ROOT/'hardware/size25-six/tidyboard.kicad_pcb'
        summary = json.loads((ROOT/'review/harness-fuse/proof/power-summary.json').read_text())
        sha = hashlib.sha256(board.read_bytes()).hexdigest()
        self.assertEqual(sha, 'fc8a07c546285d876cad1a3d0f1eba0ed5c3009cfdfbfa03d3549a4eac1c081a')
        self.assertEqual(summary['board_sha256'], sha)
        ports = summary['ports_.075']['host_only']
        for k in ('J530_V','J611_V','CM5_V'):
            self.assertGreater(ports[k], 4.75)
        for k in ('VCONN0_V','VCONN1_V'):
            self.assertLess(ports[k], 4.75)
        self.assertFalse(summary['release'])
        with (ROOT/'review/harness-fuse/bom/bom-per-ref.csv').open() as f:
            parts = {r['ref']:r['candidate_mpn'] for r in csv.DictReader(f)}
        for k,v in {'K301':'G2RL-1-E-DC12','U510':'TPS552892RYQR','U905':'TPS259474LRPWR',
                    'J800':'0022035035','U500':'OKR-T/10-W12-C','F500':'0451010.MRL'}.items():
            self.assertEqual(parts[k],v)
        self.assertNotIn('F201',parts)

    def test_pack_is_not_motor(self):
        self.assertAlmostEqual(b.hot(2), 8.47073, places=5)
        self.assertAlmostEqual(b.hot(3), 9.95648, places=5)
        self.assertAlmostEqual(b.rms([(9,b.hot(2)),(1,b.hot(3))]),8.63082,places=5)
        self.assertGreater(b.hot(9), 11)
        for vin,eta in [(9,.85),(9.7,.79)]:
            self.assertGreater(b.pack(2,b.TEST5,vin,vin,eta,eta),9)
        with self.assertRaises(ValueError): b.hot(-.02)
        self.assertAlmostEqual(b.FULL5,7.905)
        self.assertAlmostEqual(b.CAM5,2.05)
        self.assertGreater(b.charge(vad=14.25, efficiency=.85)[0],2.019)
        self.assertLess(b.charge()[0],2.019)
        self.assertAlmostEqual(b.charge()[0],1.8872,places=3)
        self.assertAlmostEqual(b.charge(vad=14.25,efficiency=.85)[0],2.1034,places=3)
        self.assertAlmostEqual(b.pack(2.5,8.5,11.233,11.233,.85,.85),7.96,places=2)

    def test_no_average_or_idle_credit(self):
        for _,_,arm,wheels in b.CYCLE:
            self.assertEqual(len(arm),5); self.assertEqual(len(wheels),2)
            self.assertGreater(min(*arm,*wheels),0)
        self.assertLess(max(sum(a)+sum(w) for _,_,a,w in b.CYCLE),2)
        self.assertGreater(min(b.STRESS.values()),2)
        self.assertGreater(b.STRESS['loss of interlock (loaded wheels + stressed moving arm)'],3)
        self.assertGreater(b.hot(b.STRESS['both HS blocked (nominal spec point) + carry grip']),11)
        self.assertGreater(b.rms([(9,2),(1,3)]),2)  # actually 2.121 A motor RMS

    def test_reverse_is_not_negative_operating_headroom(self):
        case = dict(returned_J=.001,reverse_peak_A=.20,slew_A_per_us=.05,
                    duration_s=.0005,separation_s=1,initial_V=12.25,
                    remote_peak_V=12.45,allowed_terminal_V=12.60)
        self.assertTrue(reverse_event(**case))
        self.assertTrue(reverse_event(**(case | dict(returned_J=.30,reverse_peak_A=.025,duration_s=1))))
        for changes in (dict(returned_J=.002),dict(remote_peak_V=12.61),
                        dict(separation_s=.99),dict(initial_V=12.3),dict(slew_A_per_us=.051),
                        dict(allowed_terminal_V=7.4),dict(reverse_peak_A=float('nan'))):
            self.assertFalse(reverse_event(**(case | changes)))

    def test_hard_envelope(self):
        self.assertTrue(pulse_only([(0,1,3),(1,10,2),(10,11,3)],2,3))
        for bouts in ([(0,1,3.001)],[(0,.7,2.2),(.7,1.01,2.9)],
                      [(0,.1,3),(.1,9.9,0),(9.9,10,3)],[(0,.1,3),(.2,.3,1)],
                      [(0,.1,-.1)],[(0,.1,float('nan'))]):
            self.assertFalse(pulse_only(bouts,2,3))
        self.assertFalse(pulse_only([(0,1,11),(1,11,9.01)],9,11))

    def test_pack_energy_not_only_timing(self):
        for c,h in ((9,11),(7,8)):
            trace=[(0,1,h),(1,10,c)]
            self.assertTrue(pulse_only(trace,c,h)); self.assertFalse(pack_envelope(trace,c,h))
            self.assertTrue(pack_envelope([(0,1,h),(1,10,c-1)],c,h))
            # Clean aligned buckets and low whole-run RMS; nonaligned window fails.
            self.assertFalse(pack_envelope([(0,5,1),(5,9.5,c),(9.5,10.5,h),(10.5,15,c),(15,40,1)],c,h))
            # Each 10 s window passes but a short excess at each end fails whole-run RMS.
            base=((10*c*c-.5*h*h-.1)/9.5)**.5
            self.assertLess(.5*h*h+9.5*base*base,10*c*c)
            self.assertGreater(h*h+9.5*base*base,10.5*c*c)
            self.assertFalse(pack_envelope([(0,.5,h),(.5,10,base),(10,10.5,h)],c,h))
            self.assertFalse(pack_envelope([(0,9,c)],c,h))


class Interlock(unittest.TestCase):
    def setUp(self):
        self.sup = Contract(park_deadline=3.)  # synthetic test only, no real stopping time assigned
        self.n = 0

    def go(self, cmd, p=GOOD):
        self.n += 1
        return self.sup.step(self.n/100, cmd, p)

    def start(self):
        for _ in range(102): self.assertEqual(self.go('off'),State.OFF)
        self.assertEqual(self.go('start',replace(GOOD,local_arm=True)), State.STARTUP)
        self.assertEqual(self.go('park'), State.PARK_ARM)
        for _ in range(52): self.go('drive')
        self.assertEqual(self.sup.state, State.DRIVE)

    def test_both_settles(self):
        self.start()
        self.assertEqual(self.go('park'), State.PARK_DRIVE)
        for _ in range(100): self.assertEqual(self.go('arm', replace(GOOD,wheels_still=False)), State.PARK_DRIVE)
        for _ in range(40): self.assertEqual(self.go('arm'),State.PARK_DRIVE)
        self.go('park', replace(GOOD,wheels_still=False))  # rebound restarts dwell
        for _ in range(50): self.assertEqual(self.go('arm'),State.PARK_DRIVE)
        for _ in range(2): self.go('arm')
        self.assertEqual(self.sup.state,State.ARM)
        self.assertEqual(self.go('park'),State.PARK_ARM)
        for _ in range(100): self.assertEqual(self.go('drive',replace(GOOD,arm_still=False)), State.PARK_ARM)
        for _ in range(52): self.go('drive')
        self.assertEqual(self.sup.state,State.DRIVE)

    def test_fresh_reset_edge_and_progress(self):
        self.start(); self.go('off'); self.assertEqual(self.go('start',replace(GOOD,local_arm=True)),State.FAULT)
        for bad in ('held','no_edge','discharge','deadline'):
            self.setUp()
            if bad=='deadline': self.sup=Contract()
            for _ in range(110): self.go('off',replace(GOOD,local_arm=bad=='held',discharged=bad!='discharge'))
            self.assertEqual(self.go('start',replace(GOOD,local_arm=bad!='no_edge')),State.FAULT)
        self.setUp(); self.start(); self.go('park')
        for _ in range(305): self.go('park',replace(GOOD,wheels_still=False))
        self.assertEqual(self.go('arm'),State.FAULT)

    def test_direct_handover_rejected(self):
        self.start(); self.assertEqual(self.go('arm'),State.FAULT)
        self.assertEqual(self.go('start'),State.FAULT)

    def test_park_wrong_bank(self):
        self.start(); self.go('park')
        self.assertEqual(self.go('arm',replace(GOOD,arm_still=False)),State.FAULT)

    def test_unverified_hold(self):
        self.start(); self.assertEqual(self.go('drive',replace(GOOD,arm_still=False)),State.FAULT)

    def test_stale(self):
        self.start(); self.n += 4
        self.assertEqual(self.go('drive'),State.FAULT)

    def test_signed_fault(self):
        self.start(); self.assertEqual(self.go('drive',replace(GOOD,signed_ok=False)),State.FAULT)

    def test_charge_isolation(self):
        self.assertEqual(self.go('charge',replace(GOOD,run_isolated=False)),State.FAULT)
        self.setUp(); self.assertEqual(self.go('charge'),State.CHARGE)
        self.assertEqual(self.go('off',replace(GOOD,charger_isolated=False)),State.CHARGE)
        self.assertEqual(self.go('start'),State.FAULT)
        self.setUp(); self.start(); self.assertEqual(self.go('charge'),State.FAULT)

    def test_no_blind_start_or_combined_command(self):
        self.assertEqual(self.go('start',Proof()),State.FAULT)
        self.setUp(); self.start(); self.assertEqual(self.go('drive+arm'),State.FAULT)


if __name__ == '__main__':
    unittest.main()
