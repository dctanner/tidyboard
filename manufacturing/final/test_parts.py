import csv, json, math, os, shutil, tempfile, unittest
from pathlib import Path
import pcbnew as K
from reconcile import HERE, ROOT, run, readcsv
from compare import unit, compare
from power import calc
from orient import fit
from holes import inspect

class Review(unittest.TestCase):
    def setUp(self):
        self.temp=tempfile.TemporaryDirectory(dir=os.getenv('TMPDIR','/var/tmp'));self.addCleanup(self.temp.cleanup);self.d=Path(self.temp.name)
        self.board=ROOT/'hardware/tidyboard/tidyboard.kicad_pcb';self.sch=self.board.with_suffix('.kicad_sch')
    def test_current_source_against_saved_tables(self):
        stats=run(self.board,self.sch,self.d)
        for file in ('summary.json','bom-per-ref.csv','grouped-materials.csv','lands.csv','placement-review.csv','hdmi.csv'):
            self.assertEqual((self.d/file).read_bytes(),(HERE/'data'/file).read_bytes(),file)
        self.assertEqual(stats['lcsc_matched'],stats['population']['fit'])
        self.assertEqual(stats['population']['DNP'],1)
    def test_changed_value_fails_closed(self):
        b=K.LoadBoard(str(self.board));b.FindFootprintByReference('R51').SetValue('40.2k');p=self.d/'test.kicad_pcb';K.SaveBoard(str(p),b)
        with self.assertRaisesRegex(ValueError,'value or footprint R51'):run(p,self.sch,self.d)
    def test_charge_sensor_crossed_returns_rejected(self):
        shutil.copytree(HERE/'data',self.d,dirs_exist_ok=True);f=self.d/'lands.csv';rows=readcsv(f)
        for r in rows:
            if r['ref']=='J203' and r['pad']=='4':r['net']='GND'
        with f.open('w',newline='') as h:
            w=csv.DictWriter(h,rows[0],lineterminator='\n');w.writeheader();w.writerows(rows)
        with self.assertRaisesRegex(ValueError,'J203.4'):calc(self.d)
    def test_signed_arithmetic_and_holds(self):
        shutil.copytree(HERE/'data',self.d,dirs_exist_ok=True);v=calc(self.d)
        self.assertAlmostEqual(v['usb']['J530_5V_minus_40mV_trough_V'],4.8025)
        self.assertAlmostEqual(v['usb']['J611_5V_minus_40mV_trough_V'],4.783)
        self.assertGreaterEqual(v['usb']['J611_5V_minus_40mV_trough_V'],4.75)
        c=v['converter'];self.assertGreater(c['legacy_rejected_at_9V_5p19V_A'],9)
        self.assertAlmostEqual(c['pack_steady_A'],8.4707277138);self.assertAlmostEqual(c['pack_1s_A'],9.9564766525)
        self.assertLess(c['pack_repeating_rms_A'],9);self.assertGreater(c['output_headroom_to_9A_W'],4)
        self.assertGreater(c['hard_fall_min_minus_path_sag_V'],c['converter_terminal_floor_V']);self.assertGreater(c['warning_to_hard_min_s_at_40mV_s'],c['time_s'][1])
        self.assertGreater(c['CM5_positive_contact_A']['6_equal_max_load'],c['series_test_limit_A'])
        self.assertLess(v['servo']['fast_bound_V'],12.6)
        self.assertLess(v['BMS']['UV_V_0to60C'][0],2.8)
        inspect(self.board,self.d/'hole-review.csv');self.assertEqual((self.d/'hole-review.csv').read_bytes(),(HERE/'data/hole-review.csv').read_bytes());
        c=compare(self.d);self.assertEqual(c['per_assembly_placed'],247);self.assertTrue(c['groups_missing_any_applicable_price']);self.assertEqual(str(unit('1-5:1.50,6-:1.00',5)),'1.50');self.assertEqual(str(unit('1-5:1.50,6-:1.00',6)),'1.00')
    def test_xt60_unilateral_finished_range(self):
        # Exact drawing minimum fails too: a ±.05 tool can go below it after plating.
        for short in (2.90,3.01):
            b=K.LoadBoard(str(self.board));p=b.FindFootprintByReference('J201').FindPadByNumber('1');p.SetDrillSize(K.VECTOR2I(round(1e6*short),round(1e6*short)));path=self.d/'test.kicad_pcb';K.SaveBoard(str(path),b)
            with self.assertRaisesRegex(ValueError,'J201.1'):inspect(path,self.d/'bad-tools.csv')
    def test_orientation_transform(self):
        a={'1':1+2j,'2':3+2j,'3':1+4j};b={k:(4+5j)-1j*z for k,z in a.items()};o,r,e=fit(a,b);self.assertAlmostEqual(abs(o-4-5j),0);self.assertAlmostEqual(abs(r+1j),0);self.assertAlmostEqual(e,0)
        # Noncollinear mirrored clouds must NOT be silently accepted as proper rotations.
        mirror={k:-z.conjugate() for k,z in a.items()};self.assertGreater(fit(mirror,b)[2],.35)
if __name__=='__main__':unittest.main()
