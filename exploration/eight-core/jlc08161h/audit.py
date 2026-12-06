"""Mandatory named supplier stack, matching actual gbrjob/X2 and through-span Excellon. Count geometry and labels independently. Fails functional release on any split/mixed net."""
import json,sys,hashlib
from collections import Counter
from pathlib import Path
from shapely import Polygon
from gerbonara import GerberFile
import pcbnew as k
D=Path(__file__).resolve().parent;R=D.parents[2];sys.path[:0]=[str(R/'manufacturing/size25'),str(D.parent)];import fabstack as fab
from importlib.util import spec_from_file_location,module_from_spec
sp=spec_from_file_location('fab_cam8',R/'manufacturing/size25/cam_audit.py');cm=module_from_spec(sp);sp.loader.exec_module(cm);islands=cm.main
H=fab.sha

def check(B,W):
 B,W=Path(B),Path(W);C=W/'films';card=R/'manufacturing/size25/JLC08161H-3313.json';assert H(card)=='b7dbfb8ef0690856b6e62f69cbf194bf570184a43a362e28011203870dc2c629';s=fab.native(B);assert s['name']=='JLC08161H-3313';ext=fab.files(C,8); rows=[]
 for l,e in enumerate(ext,1):
  p=fab.one(C,'*.'+e);g=GerberFile.open(p);non=sum(type(x).__name__!='Flash' for x in g.objects);assert non>0;rows.append({'l':l,'extension':e,'sha256':H(p),'non_flash':non,'artwork_objects':len(g.objects)})
 b=k.LoadBoard(str(B));p=k.SHAPE_POLY_SET();assert b.GetBoardPolygonOutlines(p,False) and p.OutlineCount()==1 and not p.HoleCount(0);c=p.Outline(0);o=Polygon([(c.CPoint(i).x/1e6,c.CPoint(i).y/1e6) for i in range(c.PointCount())]);x,y,X,Y=o.bounds;rect=(X-x)*(Y-y);assert rect<=7125 and o.area<=7120.967;return {'source_sha256':H(B),'stack_id':s['name'],'supplier_card':H(card),'supplier_code':'202604290503317156','stack':s,'box_mm2':rect,'area_mm2':o.area,'layers':rows,'files':{p.name:H(p) for p in sorted(C.iterdir())},'inspection_only':True}
if __name__=='__main__':
 B,W=map(Path,sys.argv[1:3]);j=check(B,W);part=W/'partitions.json';
 try:islands(W/'films',R/'hardware/tidyboard/checks/all-pins.csv',part)
 except AssertionError as ex:
  if str(ex)!='Plotted artwork connectivity screen failed':raise
 partition=json.loads(part.read_text());orph=partition['padless_or_mislabelled_routes'];j['padless_or_mislabelled_route_observations']=sum(map(len,orph.values()));groups=partition['components'];a=Counter(n for g in groups for n in g['labels']);opens={n:i for n,i in sorted(a.items()) if i!=1};shorts=[g['labels'] for g in groups if len(g['labels'])!=1];pins={tuple(p) for g in groups for p in g['pins']};assert len(pins)==1056 and len(a)==322;j.update(pin_identities=len(pins),named_nets=len(a),physical_named_islands=len(groups),all_single_pure=not opens and not shorts and not orph,open_nets=opens,shorts=shorts);(W/'cam.json').write_text(json.dumps(j,indent=1)+'\n');print('Fresh named stack:',len(groups),'physical named islands,',len(opens),'split nets,',len(shorts),'mixed-net islands');sys.exit(not j['all_single_pure'])
