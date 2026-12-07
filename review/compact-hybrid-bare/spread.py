"""Create continuous local relay blade spreaders in the bay, register fill/cap to actual X2 land+Excellon registration. No new rule areas, vias, or routing exclusions."""
import sys,json,hashlib,uuid
from pathlib import Path
import pcbnew as k
B=Path('hardware/compact-first-bay/tidyboard.kicad_pcb');P=Path(sys.argv[1]);pr=json.load(P.open());assert pr['board_sha256']==hashlib.sha256(B.read_bytes()).hexdigest();b=k.LoadBoard(str(B));ts={t.m_Uuid.AsString():t for t in b.GetTracks()};toV=lambda x,y:k.VECTOR2I(round(x*1e6),round(y*1e6));K=b.FindFootprintByReference('K301')
for row in pr['mismatches']:
 t=ts[row['id']];assert isinstance(t,k.PCB_VIA);on=row['in_plotted_land'];t.SetFillingMode(k.FILLING_MODE_FILLED if on else k.FILLING_MODE_FROM_BOARD);t.SetCappingMode(k.CAPPING_MODE_CAPPED if on else k.CAPPING_MODE_FROM_BOARD)
for pin in ['11','12','14']:
 pads=[p for p in K.Pads()if p.GetNumber()==pin];assert len(pads)==2;xs=sorted(p.GetPosition().x/1e6 for p in pads);y=pads[0].GetPosition().y/1e6
 for l in (k.F_Cu,k.B_Cu):
  z=k.ZONE(b);z.SetUuid(k.KIID(str(uuid.uuid5(uuid.NAMESPACE_URL,f'bare-k301-padspreader/{pin}/{l}'))));z.SetNet(pads[0].GetNet());z.SetLayer(l);z.SetAssignedPriority(83);z.SetLocalClearance(250000);z.SetMinThickness(200000);z.SetPadConnection(k.ZONE_CONNECTION_FULL);ox=z.Outline();ox.NewOutline();a,c=xs[0]-1.8,xs[1]+1.8;h=1.65;u=.60
  for x0,y0 in [(a,y-h+u),(a+u,y-h),(c-u,y-h),(c,y-h+u),(c,y+h-u),(c-u,y+h),(a+u,y+h),(a,y+h-u)]:ox.Append(toV(x0,y0))
  b.Add(z)
k.ZONE_FILLER(b).Fill(b.Zones());k.SaveBoard(str(B),b)
