"""Remove plotted, electrically isolated 33 µm² spur on top servo pour next to C530; keep all solver/test acceptance thresholds intact."""
from pathlib import Path
import pcbnew as k,sys
B=Path(__file__).resolve().parents[2]/'hardware/compact-power/tidyboard.kicad_pcb';b=k.LoadBoard(str(B));
assert not any(w.GetZoneName()=='C530 plotted servo copper spur exclusion' for w in b.Zones()), 'apply only to stage C'
z=k.ZONE(b);z.SetIsRuleArea(True);z.SetZoneName('C530 plotted servo copper spur exclusion');z.SetDoNotAllowTracks(False);z.SetDoNotAllowVias(False);z.SetDoNotAllowPads(False);z.SetDoNotAllowFootprints(False);z.SetDoNotAllowZoneFills(True);z.SetLayer(k.F_Cu);p=z.Outline();p.NewOutline()
for x,y in [(167.72,106.45),(169.38,106.45),(169.38,109.68),(167.72,109.68)]:p.Append(k.FromMM(x),k.FromMM(y))
b.Add(z);b.BuildConnectivity();k.ZONE_FILLER(b).Fill(b.Zones());k.SaveBoard(str(B),b)
