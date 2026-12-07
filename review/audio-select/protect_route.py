"""Reroute the 6 new J105_TX segments cutting across the original western +5V radial distribution. Fix the signal rather than increasing the power setting. Local readonly variant of existing path engine. Output only to named private PCB."""
import sys,os
from pathlib import Path
from geometry import *
src,dst=sys.argv[1:3];b=k.LoadBoard(src);old=list(b.GetTracks());end=[(106.59,124.51),(136.75,121.65)];rm=[]
for tr in old:
 if tr.GetNetname()=='J105_TX' and tr.GetLayer()==8 and not isinstance(tr,k.PCB_VIA):
  rm.append(tr.m_Uuid.AsString());gp=tr.GetParentGroup();gp.RemoveItem(tr) if gp else None;b.Remove(tr)
assert len(rm)==6;tmp=Path(dst).with_name('noroute.kicad_pcb');k.SaveBoard(str(tmp),b);os.environ['SOURCE']=str(tmp);os.environ['OFFSET']='91100';p=Path(__file__).with_name('route.py');ss=p.read_text().split("\nif os.getenv('REPAIR'):")[0];ss=ss.replace('L=[2,6,8,0]+([4,10] if os.getenv(\'RELIEF\') else [])','L=[2,6,0]+([4,10] if os.getenv(\'RELIEF\') else [])');ss=ss.replace('x0,y0=97.75,100.85;X=int((186.13-x0)/S);Y=int((193.25-y0)/S)','x0,y0=98.5,103.5;X=int((150-x0)/S);Y=int((146-y0)/S)');scope={};exec(compile(ss,str(p),'exec'),scope);z=scope['b'];pos0,pos1=end
for l0 in scope['L']:
 for l1 in scope['L']:
  scope['connect']((pos0,l0,'J105_TX','west'),(pos1,l1,'J105_TX','east'),.20)
  if scope['log']:break
 if scope['log']:break
assert scope['log'],'no alternative west feed bypass';k.ZONE_FILLER(z).Fill(z.Zones());k.SaveBoard(dst,z);print('recovered radial crossover',scope['log'])
