"""Pair a lower-priority L3 (In2.Cu) protected feed foil corridor with the existing L4 route. Do not supplant inner ground references or existing named supply pours; no new drills."""
from pathlib import Path
import pcbnew as k,uuid
B=Path('hardware/compact-first-bay/tidyboard.kicad_pcb');b=k.LoadBoard(str(B));n=b.FindNet('+PACK_RUN');z=k.ZONE(b);z.SetUuid(k.KIID(str(uuid.uuid5(uuid.NAMESPACE_URL,'bare/inner2/packrail'))));z.SetLayer(k.In2_Cu);z.SetNet(n);z.SetAssignedPriority(9);z.SetMinThickness(250000);z.SetLocalClearance(250000);z.SetPadConnection(k.ZONE_CONNECTION_FULL);o=z.Outline();o.NewOutline()
for x,y in [(143.8,119.05),(148.8,118.75),(153.0,119.45),(157.85,120.38),(159.0,121.3),(159.4,126.2),(163.65,129),(164.0,132.4),(163.25,134.25),(160.9,134.7),(158.75,132.4),(155.55,128.8),(152.85,124.2),(147.25,122.5),(143.75,121.65)]:o.Append(k.VECTOR2I(round(x*1e6),round(y*1e6)))
b.Add(z);k.ZONE_FILLER(b).Fill(b.Zones());k.SaveBoard(str(B),b)
