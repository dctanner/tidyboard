"""Repair measured sense-lane crossings after a bounded power slice move. Each
entry is a seed UUID sequence; remove only that contiguous run and re-land at
both original ends on exactly the same copper layer and width. No plane aliases.
"""
from local import *
from collections import Counter
def repair(src,dst,paths,report):
 b=k.LoadBoard(str(src));all0=list(b.GetTracks());todo=[]
 for run in paths:
  ts=[t for t in all0 if t.m_Uuid.AsString().split('-')[0] in run.split('+')];assert len(ts)==len(run.split('+')) and all(t.GetClass()=='PCB_TRACK' for t in ts);w,n,l=ts[0].GetWidth()/1e6,ts[0].GetNetname(),ts[0].GetLayer();assert all(t.GetNetname()==n and t.GetLayer()==l and t.GetWidth()==round(w*1e6) for t in ts);cnt=Counter(M(p) for t in ts for p in [t.GetStart(),t.GetEnd()]);a,c=[p for p,i in cnt.items() if i==1];assert all(i in (1,2) for i in cnt.values());todo.append((run,w,n,l,a,c));
  for t in ts:drop(b,t)
 ix=Index(b);regs=[]
 for run,w,n,l,a,c in sorted(todo,key=lambda x:-x[1]):
  assert all(ix.clear(n,l,w,p,p) for p in (a,c)),(run,a,c);p=None
  for step,margin in [(1.,18),(.5,13),(.25,8),(.12,5)]:
   try:p=ix.path(n,l,w,a,c,step,margin);break
   except ValueError:pass
  if p is None:raise ValueError(run)
  for j,(v,z) in enumerate(zip(p,p[1:])):
   t=k.PCB_TRACK(b);t.SetUuid(uid(f'seam:{run}:{j}'));t.SetStart(V(v));t.SetEnd(V(z));t.SetWidth(round(w*1e6));t.SetLayer(l);t.SetNetCode(b.FindNet(n).GetNetCode());b.Add(t);ix.insert(t)
  regs.append(dict(removed=run,layer=k.LayerName(l),net=n,width=w,points=p))
 b.BuildConnectivity();k.ZONE_FILLER(b).Fill(b.Zones());assert k.SaveBoard(str(dst),b);report.write_text(json.dumps(dict(source=hashlib.sha256(src.read_bytes()).hexdigest(),reroutes=regs),indent=1)+'\n')
if __name__=='__main__':repair(Path(sys.argv[1]),Path(sys.argv[2]),sys.argv[4:],Path(sys.argv[3]))
