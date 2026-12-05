#!/usr/bin/env python3
"""Run on joined PCB; reject incorrect operating floors, wrong socket maps,
impossible efficiencies and unsafe current extrapolation. No live hardware."""
import copy,csv,json,math,re,sys,unittest
from pathlib import Path
from pack_loops import evaluate as loops
from sexpr import load,kids,kid,prop,val
D=Path(__file__).resolve().parents[1];G=D.parent/'guard/tools';sys.path.insert(0,str(G));import pack_contract as p
class Pack(unittest.TestCase):
 def test_low_line_fail_closed(self):
    with self.assertRaises(AssertionError):p.evaluate(29400,34000)
    s=p.evaluate();self.assertAlmostEqual(s['pack_steady_A'],8.47072771376592);self.assertAlmostEqual(s['pack_1s_A'],9.956476652516677);self.assertGreater(s['legacy_rejected_at_9V_5p19V_A'],9)
    self.assertLess(s['time_s'][1]+1.5,s['warning_to_hard_min_s_at_40mV_s']);self.assertEqual(s['5V_rail_loads_A']['J530_VBUS'],1.5);self.assertEqual(s['5V_rail_loads_A']['J611_VBUS'],1.5);self.assertLess(s['pack_repeating_rms_A'],9)
 def test_stack_and_group(self):
    j=json.loads((D/'checks/pack-mates.json').read_text());b=load(D/'tidyboard.kicad_pcb');rows={val(prop(f,'Reference')[2]):f for f in kids(b,'footprint')};s=p.evaluate()
    self.assertEqual(set(j['endpoints']['positive'].values()),{77,79,81,83,85,87});self.assertEqual(len(j['endpoints']['return']),51)
    for r in ('CN1','CN2'):
        f=rows[r];self.assertEqual(val(prop(f,'Value')[2]),j['carrier_4mm_socket']);self.assertEqual(len(kids(f,'pad')),100);self.assertEqual({tuple(kid(t,'size')[1:]) for t in kids(f,'pad')},{('0.2','0.7')});self.assertIn('Amphenol-1004',kid(f,'model')[1])
    for side,nodes in j['endpoints'].items():
        for pad in nodes:
            r,i=pad.split('.');fp=rows[r];pt=next(t for t in kids(fp,'pad') if val(t[1])==i);self.assertEqual(val(kid(pt,'net')[1]),'+5V' if side=='positive' else 'GND')
    self.assertGreater(s['CM5_positive_contact_A']['6_equal_2p5A'],s['series_test_limit_A']);self.assertEqual(s['CM5_positive_contact_A']['no_qualified_min_leg_R_one_leg_bound'],s['CM5_feed_A']);self.assertEqual(s['CM5_IO_supply_contacts_A']['3V3_one_open_A'],.4)
 def test_mesh_hash_and_allocations(self):
    cc,mm=[json.loads((D/'checks'/f).read_text()) for f in ('compact-power.json','pack-mesh.json')];v=loops(cc,mm);self.assertEqual(v,json.loads((D/'checks/pack-loops.json').read_text()));self.assertGreater(v['cases'][-1]['U510_loop_alloc_mV'],500);damage=copy.deepcopy(mm);damage['results'][0]['R80_mohm']*=3
    with self.assertRaises(AssertionError):loops(cc,damage)
if __name__=='__main__':unittest.main()
