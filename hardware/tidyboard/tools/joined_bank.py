"""Second actual PVCC bank member, same MPN/lands, directly across opposed C107 pads.
Not a claim of MLCC ageing/ripple compliance. Recheck every pad via in final CAM.
"""
from copy import deepcopy
from gct_port import D,P,k,uid,V
from sexpr import load,save,kids,kid,prop,val,q,walk

def install():
 p=D/'battery.kicad_sch';s=load(p);c=next(t for t in kids(s,'symbol') if prop(t,'Reference')[2]=='"C107"');src=[c]+[t for t in s if isinstance(t,list) and t[0] in ('wire','label','global_label') and any(308.6<=float(z[1])<=326.40 and abs(float(z[2])-110.49)<.005 for z in (kids(t,'at') or kids(kid(t,'pts'),'xy')))];assert len(src)==5
 for t in src:
  item=deepcopy(t)
  for z in walk(item):
   if z[0] in ('at','xy'):z[2]=f'{float(z[2])+13.97:.4f}'
   elif z[0]=='uuid':z[1]=q(uid('C117/'+val(z[1])))
   elif z[0]=='property' and z[1]=='"Reference"':z[2]=q('C117')
   elif z[0]=='reference':z[1]=q('C117')
  s.append(item)
 save(p,s);b=k.LoadBoard(str(P));old=b.FindFootprintByReference('C107');new=k.Cast_to_FOOTPRINT(old.Duplicate(False));new.SetReference('C117');new.SetUuid(k.KIID(uid('fp-C117')));path=old.GetPath().AsString().rsplit('/',1)[0]+'/'+uid('C117/'+val(kid(c,'uuid')[1]));new.SetPath(k.KIID_PATH(path));new.Flip(old.GetPosition(),k.FLIP_DIRECTION_LEFT_RIGHT);new.SetOrientationDegrees(-90)
 for pad in new.Pads():pad.SetUuid(k.KIID(uid('C117-pad'+pad.GetNumber())))
 b.Add(new)
 for pad in new.Pads():
  orig=old.FindPadByNumber(pad.GetNumber());assert orig.GetPosition()==pad.GetPosition(),(orig.GetPosition(),pad.GetPosition());pad.SetNetCode(orig.GetNetCode())
  for off in ((-.50,.50) if pad.GetNumber()=='2' else (-.65,.65)):
   t=k.PCB_VIA(b);t.SetUuid(k.KIID(uid('C117-'+pad.GetNumber()+str(off))));t.SetPosition(pad.GetPosition()+V(off,0));t.SetWidth(600000);t.SetDrill(300000);t.SetViaType(k.VIATYPE_THROUGH);t.SetNetCode(pad.GetNetCode());b.Add(t)
 k.ZONE_FILLER(b).Fill(b.Zones());assert k.SaveBoard(str(P),b,True)
if __name__=='__main__':install()
