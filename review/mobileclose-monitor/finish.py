"""Small deterministic fanout cleanup after fresh routing. No rule changes. Off-pad single-face hops don't need through-holes; trim one local charge-spoke segment by 40 um for FAB clearance."""
import pcbnew as k,sys
from pathlib import Path
p=Path(sys.argv[1]).resolve();assert p.name=='tidyboard.kicad_pcb' and p.parent.name=='mobileclose-monitor';b=k.LoadBoard(str(p));xy=lambda v:(v.x/1e6,v.y/1e6);gone={('G9_AON5',145.195,93.785),('SAF_SDA',141.875,122.76),('SAF_SCL',142.595,122.21)};keep=[];c=0
for t in list(b.GetTracks()):
 n=t.GetNetname();a=xy(t.GetStart());key=(n,*a)
 if isinstance(t,k.PCB_VIA) and key in gone:gone.remove(key);keep.append(t);b.Remove(t)
 elif n=='/battery/CHARGE_BAT' and a==(150.75,143.375) and not isinstance(t,k.PCB_VIA) and abs(t.GetLength()/1e6-3.182)<.01:t.SetWidth(k.FromMM(1.16));c+=1
assert not gone and c==1,(gone,c);k.ZONE_FILLER(b).Fill(b.Zones());k.SaveBoard(str(p),b)
