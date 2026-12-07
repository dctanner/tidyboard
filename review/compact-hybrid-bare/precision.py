"""Bias only: optimize the two already-placed resistor values; main trim stays unchanged. Reinforce the U22 bias feed without using either signal reference plane."""
from pathlib import Path
import sys,pcbnew as k,uuid
D=Path('hardware/compact-first-bay');B=D/'tidyboard.kicad_pcb';b=k.LoadBoard(str(B));sys.path.insert(0,str(Path.cwd()/'hardware/tidyboard/tools'));from clearance import pt,Index
for fn in ['rail5.kicad_sch','Bias.kicad_sym','bias-parts.csv']:
 f=D/fn;s=f.read_text();assert '78.7k 0.1%' in s and '10.0k 0.1%' in s
 for u,v in [('78.7k 0.1%','14.3k 0.05%'),('10.0k 0.1%','1.80k 0.02%'),('RT0402BRD0778K7L','RG1005N-1432-W-T5'),('RT0402BRD0710KL','RG1005V-182-P-T1')]:s=s.replace(u,v)
 f.write_text(s)
b.FindFootprintByReference('R508').SetValue('14.3k 0.05%');b.FindFootprintByReference('R509').SetValue('1.80k 0.02%');ix=Index(b);n='CC_BIAS';l=k.In2_Cu;targets=[((146.94,110.67),(118.225,108.05)),((118.225,108.05),(115.784,116.18))];idx=0
for a,c in targets:
 paths=[]
 for L in [k.In2_Cu,k.B_Cu,k.F_Cu]:
  for w in [.8,.52,.3]:
   try:ps=ix.path(n,L,w,a,c,.23,4)
   except ValueError:continue
   paths.append((L,w,ps));break
  if paths:break
 if not paths:continue
 l,w,ps=paths[0]
 for a0,c0 in zip(ps,ps[1:]):
  if a0==c0:continue
  t=k.PCB_TRACK(b);t.SetUuid(k.KIID(str(uuid.uuid5(uuid.NAMESPACE_URL,'bare/final-bias-feed/'+str(idx)))));idx+=1;t.SetLayer(l);t.SetNet(b.FindNet(n));t.SetStart(pt(a0));t.SetEnd(pt(c0));t.SetWidth(round(w*1e6));b.Add(t);ix.insert(t)
 print('parallel west feed',w,ps,flush=True)
# Widen original L4 west branch selectively without moving its centreline or transitions.
for t in list(b.GetTracks()):
 if isinstance(t,k.PCB_VIA) or t.GetNetname()!=n or t.GetLayer()!=k.In3_Cu or t.GetWidth()<700000:continue
 a,c=[tuple(q/1e6 for q in p)for p in (t.GetStart(),t.GetEnd())]
 if max(a[0],c[0])>147 or min(a[0],c[0])<118:continue
 for w in [1.85,1.55,1.25,.95]:
  if ix.clear(n,t.GetLayer(),w,a,c,.23):t.SetWidth(round(w*1e6));print('bias width',a,c,w,flush=True);break
k.ZONE_FILLER(b).Fill(b.Zones());k.SaveBoard(str(B),b)
