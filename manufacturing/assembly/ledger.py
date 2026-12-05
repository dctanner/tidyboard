"""Electrical object ledger for conflict detection; not a board snapshot. Compare
full UUID + ref/pad identities before importing an ECO from this private lane.
Only board-global fill/outline can be regenerated *after* routing integration.
"""
import argparse,collections,hashlib,json
from pathlib import Path
import pcbnew as k
M=lambda p:[p.x,p.y]
def snapshot(b):
 ids={};pins={};critical={}
 for f in b.GetFootprints():
  r=f.GetReference();ids[f.m_Uuid.AsString()]=['footprint',r,f.GetFPIDAsString(),M(f.GetPosition()),f.GetOrientationDegrees(),f.IsFlipped()];
  for p in f.Pads():
   if p.GetNumber():
    key=(r,p.GetNumber());v=p.GetNetname();assert key not in pins or pins[key]==v;pins[key]=v
 for t in b.GetTracks():
  uid=t.m_Uuid.AsString();n=t.GetNetname();v=[t.GetClass(),n,t.GetLayer(),M(t.GetStart()),M(t.GetEnd())];v+=([t.GetWidth(k.F_Cu),t.GetDrillValue(),t.GetFillingMode(),t.GetCappingMode()] if isinstance(t,k.PCB_VIA) else [t.GetWidth()]+([M(t.GetMid())] if isinstance(t,k.PCB_ARC) else []));
  if uid in ids:
   assert uid=='c011f77d-9998-5a23-a555-8fe69392a5de' and ids[uid][0]==v[0]=='PCB_TRACK' and ids[uid][1]==n=='+3V3';ids[uid]=['inherited-multiset',*sorted([ids[uid],v],key=str)]
  else:ids[uid]=v
  if n.startswith(('USB','HDMI0_','CTX','CRX','PCIE_','OTG_D')) and n.endswith(('_P','_N')):critical[uid]=v
 return ids,pins,critical

def run(a,c):
 bef=k.LoadBoard(str(a));aft=k.LoadBoard(str(c));assert bef.GetCopperLayerCount()==aft.GetCopperLayerCount()==6
 A,p,g=snapshot(bef);B,q,h=snapshot(aft);assert p==q and len(p)==1056 and len(set(p.values()))==322;assert g==h and g,'changed a reviewed differential conductor';dup='c011f77d-9998-5a23-a555-8fe69392a5de';assert A[dup]==B[dup] and A[dup][0]=='inherited-multiset';rows={uid:{'before':A.get(uid),'after':B.get(uid)} for uid in sorted(A.keys()|B.keys()) if A.get(uid)!=B.get(uid)};counts=collections.Counter((r['after'] or r['before'])[0] for r in rows.values());fs=[r['after'][1] for r in rows.values() if r['after'] and r['after'][0]=='footprint'];return dict(source_sha256=hashlib.sha256(a.read_bytes()).hexdigest(),result_sha256=hashlib.sha256(c.read_bytes()).hexdigest(),numbered_pin_identities=len(p),pin_net_assignments_unchanged=True,physical_named_nets=len(set(p.values())),critical_native_primitives_unchanged=len(g),unchanged_ambiguous_donor_uuid=dup,changed_objects_by_type=counts,relocated_refs=sorted(fs),length_unit='integer nm; rotations deg',scope='footprint poses, routed tracks/arcs/vias/flags; global outlines and fill are deliberately not transplantable. Each UUID/pad mutation requires compatible pre-state. Never replace an unrelated board.',conflict_keys=rows)
if __name__=='__main__':print(json.dumps(run(*map(Path,__import__('sys').argv[1:])),indent=1))
