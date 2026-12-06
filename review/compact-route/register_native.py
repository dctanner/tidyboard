"""Use the inherited complete registration, with orientation-independent endpoint
pairing on residual Gerber strokes. Lexicographic sorting of originally vertical
arc ends can reverse nearest endpoints after submicron plot rounding. Preserve
all original tolerances and one-to-one multiplicities, also compare arc midpoint.
"""
from pathlib import Path
import sys,math,json,collections
sys.path.insert(0,str(Path(__file__).resolve().parents[2]/'manufacturing/size25'));import register as r

def match(want,observed,ext):
 for (net,w,pts,arc),count in (observed-want).items():
  for _ in range(count):
   opts=[key for key,v in want.items() if v>observed[key] and key[:2]==(net,w) and key[3]==arc and min(max(math.dist(a,b) for a,b in zip(order,key[2])) for order in (pts,pts[::-1]))<.001];assert len(opts)==1,(ext,net,pts,opts);want[opts[0]]-=1;want[net,w,pts,arc]+=1
 assert want==observed
r.match_tracks=match
B,F=map(Path,sys.argv[1:]);reg=r.reg(B,F);b=r.k.LoadBoard(str(B));arcs={}
for l,ext in zip(b.GetEnabledLayers().CuStack(),r.files(F,6)):
 natives=[(t.GetNetname(),r.xy(t.GetMid())) for t in b.GetTracks() if isinstance(t,r.k.PCB_ARC) and t.GetLayer()==l];err=[]
 for t,attr in r.read_x2(r.one(F,'*.'+ext)):
  if type(t).__name__!='Arc' or r.classify(t)!='track':continue
  n=attr['.N'][0];q=r.mid(t);opts=[(math.dist(q,p),i) for i,(net,p) in enumerate(natives) if n==net and math.dist(q,p)<.001];assert len(opts)==1,(ext,n,q,opts);d,i=opts[0];natives.pop(i);err.append(d)
 assert not natives;arcs[ext]=dict(count=len(err),max_midpoint_delta_mm=max(err,default=0))
reg['checked_native_plot_arc_midpoints']=arcs;print(json.dumps(reg,indent=2))
