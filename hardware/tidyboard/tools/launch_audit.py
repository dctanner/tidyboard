"""Measure actual GCT launches: identity of every replaced source stroke; never mark it retained."""
import collections,math,json
import pcbnew as k
from gct_port import uid

def audit(source,b):
 ref=b.FindFootprintByReference('J611');assert ref.GetFPIDAsString()=='TidyJoined:USB4081-03-A';coords=lambda p:tuple(v/1e6 for v in p);maps={t.m_Uuid.AsString():t for t in b.GetTracks()};old={t.m_Uuid.AsString():t for t in source.GetTracks()};rm={}
 for n,nums,ids in [('CRX1_N','10','5210b10f-e332-46e1-beaa-bcbf00d99dae 1417cdca-6c37-4ca2-a6b0-875954da52a0 258dd7e1-3af9-4630-8614-311b54fd9ede 1ce65ad5-409c-4aa9-80b2-a510046abd91'),('CRX1_P','11','eb1f2c24-8e31-4f91-886b-00b7b1b46ab3 0fa21496-734c-4755-9518-a51be6fda206 bffced48-1e18-420d-8deb-e9fc6f6df3cf b187e672-2a01-4413-a450-1b9a7594b71a')]:
  src='B'+nums;pad=ref.FindPadByNumber(src);via=maps[uid('transition:'+src)];route=maps[uid(src+'short0')];assert route.GetEnd()==via.GetPosition() and pad.HitTest(via.GetPosition()) and via.GetNetname()==route.GetNetname()==pad.GetNetname()==n;pt=route.GetStart();assert any(t.GetNetname()==n and t.GetLayer()==k.B_Cu and pt in (t.GetStart(),t.GetEnd())and t!=route for t in maps.values());assert route.GetLayer()==k.B_Cu
  for id in ids.split():
   t=old[id];assert t.GetNetname()==n and t.GetLayer()==k.B_Cu and id not in maps and all(171<x<173 and 102<=y<103.1 for x,y in map(coords,(t.GetStart(),t.GetEnd())));rm[id]=n
 # Match planar lengths on BOTH sides of HD3SS3220 for each orientation. No claim for connector delay.
 lengths=collections.Counter();vias=collections.Counter()
 for t in b.GetTracks():
  if isinstance(t,k.PCB_VIA):vias[t.GetNetname()]+=1
  else:lengths[t.GetNetname()]+=t.GetLength()/1e6
 rows=[]
 for a,x,z,y in [('USB31_TX_P','CTX1_P','USB31_TX_N','CTX1_N'),('USB31_TX_P','CTX2_N','USB31_TX_N','CTX2_P'),('USB31_RX_P','CRX1_N','USB31_RX_N','CRX1_P'),('USB31_RX_P','CRX2_N','USB31_RX_N','CRX2_P')]:
  skew=lengths[a]+lengths[x]-lengths[z]-lengths[y];assert abs(skew)<.015 and vias[a]+vias[x]==vias[z]+vias[y],(x,y,skew);rows.append(dict(legs=[a,x,z,y],planar_skew_mm=round(skew,6),transitions_each=vias[a]+vias[x]))
 return set(rm),rows
