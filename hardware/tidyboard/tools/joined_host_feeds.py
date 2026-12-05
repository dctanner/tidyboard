"""Short independent +5V connections from both protected switch inputs to the existing L4 5V plane. No trim, Rp, source-current or CM5 contact rating change."""
from pathlib import Path
import uuid,pcbnew as k
D=Path(__file__).resolve().parents[1];PCB=D/'tidyboard.kicad_pcb'
def point(a):return k.VECTOR2I(*(round(v*1e6) for v in a))
def ident(s):return k.KIID(str(uuid.uuid5(uuid.NAMESPACE_URL,'tidyboard/joined-power/'+s)))
def apply(b):
 for r,num,points in [('U530','2',[(158.1,81.95),(158.15,81.90)]),('U530','4',[(158.25,80.95)]),('U12','2',[(156.7915,105.3365),(157.2915,105.8365)])]:
  f=b.FindFootprintByReference(r);p=f.FindPadByNumber(num);n=p.GetNetCode();assert p.GetNetname()=='+5V';last=p.GetPosition();tag=r+'.'+num
  q=point(points[-1]);assert any(z.GetNetname()=='+5V' and z.IsOnLayer(k.In3_Cu) and z.HitTestFilledArea(k.In3_Cu,q) for z in b.Zones());v=k.PCB_VIA(b);v.SetUuid(ident(tag+'-via'));assert not any(t.m_Uuid==v.m_Uuid for t in b.GetTracks());v.SetPosition(q);v.SetWidth(550000);v.SetDrill(250000);v.SetViaType(k.VIATYPE_THROUGH);v.SetNetCode(n);v.SetFrontTentingMode(k.TENTING_MODE_TENTED);v.SetBackTentingMode(k.TENTING_MODE_TENTED);b.Add(v)
  for i,a in enumerate(points):
   t=k.PCB_TRACK(b);t.SetUuid(ident(tag+str(i)));t.SetNetCode(n);t.SetLayer(f.GetLayer());t.SetStart(last);last=point(a);t.SetEnd(last);t.SetWidth(280000);b.Add(t)
 k.ZONE_FILLER(b).Fill(b.Zones());b.BuildConnectivity()
if __name__=='__main__':
 b=k.LoadBoard(str(PCB));apply(b);assert k.SaveBoard(str(PCB),b,True)
