"""Tests on native SCH/PCB and actual measured R5 boxes. No live equipment."""
import sys,json,csv,hashlib
import pcbnew as k
from keyed_eco import BOARD,D,GH,pt,load,kids,kid,prop,val
from fit_paths import screen
from keyed_legends import LABELS
cm5=json.load(open(sys.argv[1]));b=k.LoadBoard(str(BOARD));j=b.FindFootprintByReference('J103');fan=b.FindFootprintByReference('J102');assert j.GetValue()==GH and fan.GetValue()=='SM04B-SRSS-TB(LF)(SN)'
for fp,pitch,size in [(j,1.25,pt(.6,1.7)),(fan,1.,pt(.6,1.55))]:
 for i in range(1,4):
  p,q=fp.FindPadByNumber(str(i)),fp.FindPadByNumber(str(i+1));assert abs((p.GetPosition()-q.GetPosition()).EuclideanNorm()/1e6-pitch)<.001 and p.GetSize()==size
assert all(p.GetNetname()=='GND' for p in j.Pads() if p.GetNumber() in ('5','6'));assert j.GetOrientationDegrees()==-90 and not j.IsFlipped()
for n,xy in [('5',(3.725,1.35)),('6',(-3.725,1.35))]:p=j.FindPadByNumber(n);assert p.GetFPRelativePosition()==pt(*xy) and p.GetSize()==pt(1,2.7)
orig=D.parents[1]/'vendor/argo-v2/KiCad/argo-v2.kicad_pcb';assert all(not b.FindFootprintByReference(r) for r in ('DPHY1','DPHY2'))
for r in ('J102','J103','J101','J104','J105','HDMI1','CN1','CN2','J530','J611','J610','J201','J202','J203','J401','J800','SW900'):assert b.FindFootprintByReference(r)
s=load(D/'io.kicad_sch');sel=next(a for a in kids(s,'symbol') if val(prop(a,'Reference')[2])=='J103');assert val(kid(sel,'lib_id')[1])=='KeyedEco:GH4-SIDE' and val(prop(sel,'Supplier Part')[2])=='C189895'
# Mutation: an unknown B-side fitted object in the projected module must not disappear.
f=b.FindFootprintByReference('R53');f.SetReference('UNBOUNDED');
try:screen(b,cm5)
except ValueError as e:assert 'unbounded CM5 underside body: UNBOUNDED' in str(e)
else:raise AssertionError('failed to catch unbounded new underside body')
f.SetReference('R53')
# Mutation: exhaust installed R5 Z clearance, without deleting any obstacle.
mock=[list(row) for row in cm5]
for a in mock:a[2]-=2.;a[5]-=2. # 4 mm actual stack; force a known-conflicting 2 mm stack
u=screen(b,mock);assert 'J104 fitted body conflicts with CM5' in u['objections'] and 'J101 fitted body conflicts with CM5' in u['objections']
print('Native mating, pitch, GH land drawing, role, SCH identity and two fail-closed Z mutations PASS')
