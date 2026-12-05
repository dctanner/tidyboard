"""Shift the full reversed 3S register, XT60/fuse and six-mm east return together.
Identity-based on the stable exchange; change only local board objects or the ends
of their real routed seams. J301 and relay contacts, the CM5, and both hosts stay.
"""
from local import *
from collections import defaultdict
def run(src,dst,shift,report,lower=False):
 b=k.LoadBoard(str(src));spec=json.loads(Path(__file__).with_name('pack-cell.json').read_text());fs=b.FindFootprintByReference;tsel=set(spec['tracks']);refs=set(spec['refs']);pads=defaultdict(set);tracks=list(b.GetTracks());offset=V(shift)
 if lower:refs={r for r in refs if fs(r).GetPosition().y>=163e6 and r!='F201'}
 fixed={(p.GetNetname(),M(p.GetPosition())) for f in b.GetFootprints() if f.GetReference() not in refs for p in f.Pads()}
 for f in b.GetFootprints():
  for p in f.Pads():pads[p.GetNetname()].add(f.GetReference())
 exclusive={n for n,rs in pads.items() if n and rs<=refs};local=[t for t in tracks if t.m_Uuid.AsString() in tsel and (not lower or min(t.GetStart().y,t.GetEnd().y)>=162e6) or t.GetNetname() in exclusive];ends={(t.GetNetname(),M(v)) for t in local for v in (t.GetStart(),t.GetEnd())}|{(p.GetNetname(),M(p.GetPosition())) for r in refs for p in fs(r).Pads()};keys={t.m_Uuid.AsString() for t in local};changes=[]
 # Relay feed and independent broad returns are two-ended cross-cell routes;
 # transform only the pack-side waypoints. Never move a rigid J301 pad by proximity.
 for t in tracks:
  n=t.GetNetname();a,c=M(t.GetStart()),M(t.GetEnd());l=t.GetLayer();w=0 if t.GetClass()=='PCB_VIA' else t.GetWidth()/1e6
  if n=='GND' and w in (2.1,2.2,3.,6.) and max(a[0],c[0])>=200:
   for z in [a,c]:
    if z[0]>=197:ends.add((n,z))
  if n=='/battery/FUSED_POS' and min(a[0],c[0])>205 and max(a[1],c[1])>159:
   for z in [a,c]:
    if z[1]>154:ends.add((n,z))
 ends-=fixed
 for t in tracks:
  key=t.m_Uuid.AsString();n=t.GetNetname();a,c=M(t.GetStart()),M(t.GetEnd());aa,cc=(n,a) in ends,(n,c) in ends
  if key in keys or aa and cc:t.Move(offset)
  elif aa or cc:
   assert t.GetClass()=='PCB_TRACK';side='Start' if aa else 'End';getattr(t,'Set'+side)(getattr(t,'Get'+side)()+offset);changes.append([key,n,side])
 for r in refs:fs(r).Move(offset)
 for t in b.GetDrawings():
  if t.GetClass()=='PCB_TEXT' and t.GetLayer() in (k.F_SilkS,k.B_SilkS) and t.GetText().split()[0].split(':')[0] in refs:t.Move(offset)
 b.BuildConnectivity();k.ZONE_FILLER(b).Fill(b.Zones());assert k.SaveBoard(str(dst),b); report.write_text(json.dumps(dict(source=hashlib.sha256(src.read_bytes()).hexdigest(),shift=shift,refs=sorted(refs),routed_local_count=len(keys),seams=changes),indent=1)+'\n')
if __name__=='__main__':run(Path(sys.argv[1]),Path(sys.argv[2]),tuple(map(float,sys.argv[3:5])),Path(sys.argv[5]),'--lower' in sys.argv)
