"""Post-join ECO. Run on a disposable, joined dbadf3a-equivalent board before final refill.
GH SHROUD IS NOT SH. No group or interface deleted. Local stable instance IDs.
"""
from pathlib import Path
import os,copy,uuid
import pcbnew as k
from sexpr import load,kids,kid,prop,val,q,save,parse
D=Path(__file__).resolve().parents[1]; LIB=D/'TidyJoined.pretty'; BOARD=D/'tidyboard.kicad_pcb'
GH='SM04B-GHS-TB(LF)(SN)'; GHLIB='JST_GH_SM04B-GHS-TB_1x04-1MP_P1.25mm_Horizontal'; GHID='TidyJoined:GH4-SIDE'; USB='USB-C-SMD_TYPEC-304J-BCP16'; USBID='TidyJoined:TYPEC-304J-NPTH'; URL='https://www.jst.com/wp-content/uploads/2025/06/eGH.pdf'
fields={'Value':GH,'Footprint':GHID,'Datasheet':URL,'Manufacturer Part':GH,'Manufacturer':'JST','Supplier Part':'C189895','Supplier':'LCSC','LCSC Part Name':GH,'Description':'GH 1.25mm; GHR-04V-S mating housing; grounded retention tabs 5/6'}
def uid(s):return str(uuid.uuid5(uuid.NAMESPACE_URL,'tidyboard/keyed-eco/'+str(s)))
def pt(x,y):return k.VECTOR2I(round(x*1e6),round(y*1e6))
def masters():
 g=load(Path(os.environ['KICAD10_FOOTPRINT_DIR'])/'Connector_JST.pretty'/(GHLIB+'.kicad_mod'));g[1]=q('GH4-SIDE');prop(g,'Value')[2]=q(GH)
 for p in kids(g,'pad'):
  if val(p[1])=='MP':p[1]=q('5' if float(kid(p,'at')[1])>0 else '6')
 save(LIB/'GH4-SIDE.kicad_mod',g)
 u=load(D.parent/'usb-argo/argo-v2-easyedapro.pretty'/(USB+'.kicad_mod'));u[1]=q('TYPEC-304J-NPTH');locs=[p for p in kids(u,'fp_poly') if val(kid(p,'layer')[1])=='Edge.Cuts'];assert len(locs)==2
 for p in locs:u.remove(p)
 for x in [-2.89,2.89]:u.append(parse(f'(pad "" np_thru_hole circle(at {x} -1.2185)(size .65 .65)(drill .65)(clearance .205)(layers "*.Cu" "*.Mask")(uuid "{uid(x)}"))'))
 save(LIB/'TYPEC-304J-NPTH.kicad_mod',u)
 name='AMASS_XT60PW-M_1x02_P7.20mm_Horizontal';x=load(LIB/(name+'.kicad_mod'))
 for p in kids(x,'pad'):
  if val(p[1]):kid(p,'drill')[1:] = ['2.95']
  else:kid(p,'drill')[1:]=['oval','.85','1.95'];kid(p,'size')[1:]=['1.25','2.35']
 save(LIB/(name+'.kicad_mod'),x)
def schematic():
 p=D/'io.kicad_sch';s=load(p);a=next(n for n in kids(s,'symbol') if prop(n,'Reference')[2]==q('J103'));src=copy.deepcopy(next(n for n in kids(kid(s,'lib_symbols'),'symbol') if n[1]==kid(a,'lib_id')[1]));sym='GH4-SIDE';fid='KeyedEco:'+sym
 for key,v in fields.items():
  for item in [a,src]:
   if v:prop(item,key)[2]=q(v)
   else:item.remove(prop(item,key))
 kid(src,'symbol')[1]=q(sym+'_1_0');src[1]=q(sym);save(D/'KeyedEco.kicad_sym',['kicad_symbol_lib',['version','20250114'],['generator','kicad_symbol_editor'],src]);src[1]=q(fid);kid(s,'lib_symbols').append(src);kid(a,'lib_id')[1]=q(fid);save(p,s)
 table=load(D/'sym-lib-table');table.append(parse('(lib(name "KeyedEco")(type "KiCad")(uri "${KIPRJMOD}/KeyedEco.kicad_sym")(options "")(descr "GH keyed harness"))'));save(D/'sym-lib-table',table)
 p=D/'service.kicad_sch';s=load(p);a=next(n for n in kids(s,'symbol') if prop(n,'Reference')[2]==q('J610'));prop(a,'Footprint')[2]=q(USBID);save(p,s)
def apply(b):
 old=b.FindFootprintByReference('J103');assert old.GetValue().startswith('SM04B-SRSS') and old.GetOrientationDegrees()==-90
 group=old.GetParentGroup();g=k.FootprintLoad(str(LIB),'GH4-SIDE');g.SetReference('J103');g.SetValue(GH);g.SetUuid(old.m_Uuid);g.SetPath(old.GetPath());g.SetFPIDAsString(GHID);g.SetPosition(old.GetPosition()+pt(0,1.0));g.SetOrientationDegrees(-90);g.Reference().SetVisible(False);g.Value().SetVisible(False)
 for key,v in fields.items():
  if key in ('Value','Footprint') or not v:continue
  g.SetField(key,v);fld=next(t for t in g.GetFields() if t.GetName()==key);fld.SetVisible(False);fld.SetLayer(k.F_Fab)
 for num,p in enumerate(g.GraphicalItems()):p.SetUuid(k.KIID(uid('gh-graphics'+str(num))))
 for p in g.GetFields():p.SetUuid(k.KIID(uid('gh-field'+p.GetName())))
 for p in g.Pads():
  src=old.FindPadByNumber(p.GetNumber());start=src.GetPosition();p.SetUuid(src.m_Uuid);p.SetNetCode(src.GetNetCode());ends=[t for t in b.GetTracks()if t.GetLayer()==k.F_Cu and start in (t.GetStart(),t.GetEnd())];assert len(ends)==1
  t=ends[0];assert t.GetNetCode()==src.GetNetCode();(t.SetStart if t.GetStart()==start else t.SetEnd)(p.GetPosition())
 group.RemoveItem(old);b.Remove(old);old.thisown=False;b.Add(g);group.AddItem(g)
 for p in g.Pads():p.SetNetCode(old.FindPadByNumber(p.GetNumber()).GetNetCode())
 for start,end in [(pt(145.438,80.350),pt(145.55,81.025)),(pt(147.0375,81.3505),pt(147.55,82.05))]:
  via,=[v for v in b.GetTracks() if isinstance(v,k.PCB_VIA) and v.GetPosition()==start];leg=[t for t in b.GetTracks() if not isinstance(t,k.PCB_VIA) and start in (t.GetStart(),t.GetEnd())];assert len(leg)==2
  via.SetPosition(end)
  for t in leg:(t.SetStart if t.GetStart()==start else t.SetEnd)(end)
 cap=b.FindFootprintByReference('C530');p=cap.FindPadByNumber('1');start=p.GetPosition();feed=[t for t in b.GetTracks() if t.GetNetCode()==p.GetNetCode() and t.GetEnd()==start];assert len(feed)==1;cap.Move(pt(2.25,.75));feed[0].SetEnd(p.GetPosition())
 f=b.FindFootprintByReference('J610');found=[d for d in f.GraphicalItems() if d.GetLayer()==k.Edge_Cuts];assert len(found)==2
 for d in found:
  pos=d.GetBoundingBox().GetCenter();p=k.PAD(f);p.SetShape(k.PAD_SHAPE_CIRCLE);p.SetAttribute(k.PAD_ATTRIB_NPTH);p.SetLayerSet(k.PAD.UnplatedHoleMask());p.SetSize(pt(.65,.65));p.SetLocalClearance(205000);p.SetDrillSize(pt(.65,.65));p.SetUuid(d.m_Uuid);p.SetOrientation(f.GetOrientation());p.SetPosition(pos);f.Remove(d);d.thisown=False;f.Add(p);assert p.GetFPRelativePosition().y==-1218500
 f.SetFPIDAsString(USBID)
 f=b.FindFootprintByReference('J201')
 for p in f.Pads():
  if p.GetNumber():p.SetDrillSize(pt(2.95,2.95))
  else:p.SetSize(pt(1.25,2.35));p.SetDrillSize(pt(.85,1.95))
if __name__=='__main__':
 b=k.LoadBoard(str(BOARD));masters();apply(b);schematic();k.ZONE_FILLER(b).Fill(b.Zones());assert k.SaveBoard(str(BOARD),b,True)
