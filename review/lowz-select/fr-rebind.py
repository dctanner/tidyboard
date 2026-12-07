"""Offline deterministic native ECO from the four-hybrid repair, then rerun exact charger donor route on its disjoint patch. No edits to active checkout."""
import hashlib,json,sys,gc,math
from pathlib import Path
import pcbnew as k
gc.disable();D=Path(sys.argv[1]).resolve();B=D/'tidyboard.kicad_pcb';assert D!=Path('hardware/lowz-select').resolve();H=lambda p:hashlib.sha256(p.read_bytes()).hexdigest();src=Path(__file__).resolve().parent;m=json.loads((src/'fr-layout.json').read_bytes());assert H(B)==m['source_sha256'];b=k.LoadBoard(str(B));f=b.FindFootprintByReference('C911');f.SetOrientationDegrees(m['orientation_deg']);f.SetPosition(k.VECTOR2I(*m['FR_pad1_xy_nm']));f=b.FindFootprintByReference('D902');f.Flip(f.GetPosition(),k.FLIP_DIRECTION_LEFT_RIGHT);f.SetPosition(k.VECTOR2I(176640000,148320000));tracks={o.m_Uuid.AsString():o for o in b.GetTracks()};
for id,n,l,a,c,w,dr in m['remove']:
 o=tracks[id];assert o.GetNetname()==n and list(o.GetStart())==a and list(o.GetEnd())==c
 if g:=o.GetParentGroup():g.RemoveItem(o)
 b.Remove(o);o.thisown=False
for id,n,l,a,c,w,dr in m['add']:
 if l=='via':o=k.PCB_VIA(b);o.SetPosition(k.VECTOR2I(*a));o.SetDrill(dr)
 else:o=k.PCB_TRACK(b);o.SetLayer(b.GetLayerID(l));o.SetStart(k.VECTOR2I(*a));o.SetEnd(k.VECTOR2I(*c))
 o.SetUuid(k.KIID(id));o.SetWidth(w);o.SetNet(b.FindNet(n));b.Add(o)
z=k.ZONE(b);z.SetUuid(k.KIID(m['zone_id']));z.SetZoneName(m['zone_name']);z.SetIsRuleArea(True);z.SetDoNotAllowTracks(True);z.SetDoNotAllowVias(True);z.SetDoNotAllowZoneFills(True);z.SetDoNotAllowPads(False);z.SetDoNotAllowFootprints(False);z.SetLayer(k.B_Cu);p=z.Outline();p.NewOutline()
for v in m['zone_polygon_nm']:p.Append(k.VECTOR2I(*v))
b.Add(z);z.thisown=False;k.SaveBoard(str(B),b);bb=k.LoadBoard(str(B));k.ZONE_FILLER(bb).Fill(bb.Zones());k.SaveBoard(str(B),bb);inter=H(B);assert inter=='625ac7db1e68318788308d528418359718879d64415f7324ef4dd5d549fbea54',inter
p=src.parent/'charge-pair/route.py';text=p.read_text();old='03f69d6187d06cda9abeff551627899f72d70b100fbc32ed4f797fd07813f0fe';assert text.count(old)==1;exec(compile(text.replace(old,inter),str(p),'exec'),{'__name__':'__main__'});assert H(B)=='24349a6b59d3e1578b27f195ba7f1bd11bf39106ea1cc164cc27186e4ed1d3fd';print('Retained FR + two low-drive switch integration, byte-identical')
