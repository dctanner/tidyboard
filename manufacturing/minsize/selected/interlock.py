"""Finish the joined narrow wing and converter registers on an independent native candidate.
Do not edit rules, omit pins, or use results without compiled geometry and fit validation.
"""
import pcbnew as k
import sys
from pathlib import Path

def apply(src,out):
 b=k.LoadBoard(str(src));V=lambda x,y:k.VECTOR2I(round(x*1e6),round(y*1e6));
 def delta(p,n):
  x,y=(v/1e6 for v in p)
  if y==181 and 224<=x<=227:return V(-1.2,-1.65)
  if (x,y)==(225,174.68) and n=='/battery/SHUNT_LOW':return V(0,.9)
  if 146<=y<=155 and x>=228.9:return V(-.24,0)
  if x>197 and (y>=193 or x>218 and y>=179):return V(0,-1.65)
  return V(0,0)
 for f in b.GetFootprints():
  f.Move(delta(f.GetPosition(),''))
 for t in b.GetTracks():
  a,c=t.GetStart(),t.GetEnd();d,e=delta(a,t.GetNetname()),delta(c,t.GetNetname())
  if d==e:t.Move(d)
  else:
   assert t.GetClass()=='PCB_TRACK';t.SetStart(a+d);t.SetEnd(c+e)
 for s in b.GetDrawings():
  if s.GetLayer()==k.Edge_Cuts:
   def edge(a):return V(236.5 if a.x==237000000 else a.x/1e6,205.7 if a.y==207350000 else a.y/1e6)
   s.SetStart(edge(s.GetStart()));s.SetEnd(edge(s.GetEnd()))
  elif isinstance(s,k.PCB_TEXT):s.Move(delta(s.GetPosition(),''))
 b.BuildConnectivity();k.ZONE_FILLER(b).Fill(b.Zones());assert k.SaveBoard(str(out),b)
if __name__=='__main__':apply(*map(Path,sys.argv[1:]))
