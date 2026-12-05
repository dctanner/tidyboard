"""Use the real 2220 pattern for U500 50V input and guard 25V timer capacitors."""
import os
from gct_port import D,P,k,V,uid
from sexpr import load,save,kids,prop,val,q

def install():
 b=k.LoadBoard(str(P));lib=os.path.join(os.environ['KICAD10_FOOTPRINT_DIR'],'Capacitor_SMD.pretty');name='C_2220_5750Metric';fid='Capacitor_SMD:'+name
 for r,sheet,dx,dy in [('C500','rail5',-1.2,2.4),('C905','guard',1.2,2.8)]:
  old=b.FindFootprintByReference(r);f=k.FootprintLoad(lib,name);f.SetFPIDAsString(fid);f.SetValue(old.GetValue());f.SetReference(r);f.SetUuid(old.m_Uuid);f.SetPath(old.GetPath());origin=old.GetPosition();f.SetPosition(origin+V(dx,dy));assert old.IsFlipped();oset={a.GetNumber():(a.m_Uuid,a.GetNetCode(),a.GetPosition()) for a in old.Pads()};angle=old.GetOrientation();b.Remove(old);old.thisown=False;b.Add(f);f.Flip(f.GetPosition(),k.FLIP_DIRECTION_LEFT_RIGHT);f.SetOrientation(angle);f.Reference().SetVisible(False);f.Value().SetVisible(False)
  for p in f.Pads():
   n=p.GetNumber();u,net,pos=oset[n];p.SetUuid(u);p.SetNetCode(net);t=k.PCB_TRACK(b);t.SetUuid(k.KIID(uid(r+'-lead-'+n)));t.SetNetCode(net);t.SetLayer(k.B_Cu);t.SetWidth(1000000 if r=='C500' else 300000);t.SetStart(pos);t.SetEnd(p.GetPosition());b.Add(t)
  sp=D/(sheet+'.kicad_sch');sch=load(sp);s=next(t for t in kids(sch,'symbol') if val(prop(t,'Reference')[2])==r);prop(s,'Footprint')[2]=q(fid);save(sp,sch)
 k.ZONE_FILLER(b).Fill(b.Zones());assert k.SaveBoard(str(P),b,True)
if __name__=='__main__':install()
