"""Routed experimental supply-stitch variant, no decrease in loads or electrical limits. Keep negative control intact."""
from pathlib import Path
import pcbnew as k,shutil,sys,hashlib
D=Path(__file__).resolve().parent;H=D.parents[1]/'hardware';src=H/'mobile7-candidate';dst=Path(sys.argv[1]).resolve();assert dst!=src and not dst.exists();dst.mkdir(parents=True)
for p in src.iterdir():
 if p.name not in ('tidyboard.kicad_pcb','tidyboard.kicad_prl','README.md') and not p.name.startswith('~'):(dst/p.name).symlink_to(__import__('os').path.relpath(p,dst),target_is_directory=p.is_dir())
bp=dst/'tidyboard.kicad_pcb';b=k.LoadBoard(str(src/bp.name));m=k.FromMM
# Use electrically different foil layers, not redundant net labels on a single sheet. Retain solid GND reference on In1.
def zone(n,l,points,pri):
 z=k.ZONE(b);z.SetNet(b.FindNet(n));z.SetLayer(l);z.SetPadConnection(k.ZONE_CONNECTION_FULL);z.SetLocalClearance(m(.30));z.SetMinThickness(m(.25));z.SetAssignedPriority(pri);z.SetIslandRemovalMode(k.ISLAND_REMOVAL_MODE_ALWAYS);o=z.Outline();o.NewOutline()
 for x,y in points:o.Append(m(x),m(y))
 b.Add(z)
# Sew U500 PTH power to full native donor bank, and donor load bank back to the true original distribution, not testpoint only.
zone('FIVE_IN',k.In3_Cu,[(146.6,132.9),(151,132.9),(169,138),(195,152.5),(195,159.4),(191,159.4),(165,145.5),(146.6,138)],910)
zone('+5V',k.In2_Cu,[(138.7,134.2),(147,134.2),(166,144),(195,164.7),(195,171.5),(190.6,171.5),(161,151.5),(138.7,144)],911)
# An overlapping old plane has no same-layer clearance to its own fill and is joined wherever the new zone meets it.
for z in b.Zones():z.UnFill()
k.ZONE_FILLER(b).Fill(b.Zones());k.SaveBoard(str(bp),b);print(bp,hashlib.sha256(bp.read_bytes()).hexdigest())
