"""Specific supplier drawing ECO, derived from independent library masters, on the process+fit PCB."""
import sys,os,math,uuid
from pathlib import Path
import pcbnew as k
from sexpr import load,save,kids,kid,prop,val,q
D=Path(__file__).resolve().parents[1];NAME='TidyJoined';refs=('J201','Q101','Q102','Q201','Q202','Q301','C526','HDMI1');lib=D/(NAME+'.pretty')
def pt(x,y):return k.VECTOR2I(round(1e6*x),round(1e6*y))
def change(f,r):
 if r=='J201':
  for p in f.Pads():
   if p.GetNumber():p.SetDrillSize(pt(2.90,2.90))
   else:p.SetSize(pt(1.20,2.30));p.SetDrillSize(pt(.80,1.90))
  # Remove only front silk portion rather than milling through ink. Preserve fab/courtyard.
  for g in list(f.GraphicalItems()):
   if g.GetLayer()!=k.F_SilkS or not isinstance(g,k.PCB_SHAPE):continue
   def local(v):
    d=v-f.GetPosition();a=math.radians(f.GetOrientationDegrees());return (d.x*math.cos(a)-d.y*math.sin(a))/1e6,(d.x*math.sin(a)+d.y*math.cos(a))/1e6
   if min(local(v)[1] for v in (g.GetStart(),g.GetEnd())) < -16.0:f.Remove(g);g.thisown=False
 elif r.startswith('Q'):
  for p in f.Pads():assert tuple(p.GetDrillSize())==(1100000,1100000);p.SetDrillSize(pt(1.2,1.2))
 elif r=='C526':
  f.Models().clear();m=k.FP_3DMODEL();m.m_Filename='${KICAD10_3DMODEL_DIR}/Capacitor_SMD.3dshapes/CP_Elec_6.3x7.7.step';f.Add3DModel(m)
 elif r=='HDMI1':
  y1=f.FindPadByNumber('1').GetFPRelativePosition().y/1e6
  for p in f.Pads():
   if p.GetNumber()=='20':
    a=p.GetFPRelativePosition();p.SetSize(pt(1.10,1.38));p.SetFPRelativePosition(pt(math.copysign(2.725,a.x),y1+(.275 if a.y<0 else 4.475)))
 else:raise ValueError(r)
def hdmi_aux(b):
 # Move only last 5V spur around corrected shell. HDMI data pairs are untouched.
 ts={t.m_Uuid.AsString():t for t in b.GetTracks()};ids=('3686077e-aadd-475b-a8bb-3082baff25e2','c9ef6010-5e18-42c6-a65d-6b18943f73d9','dcc182f0-5656-59bc-a0a4-67bd1e60b0f4');g=ts[ids[0]].GetParentGroup();n=ts[ids[0]].GetNetCode();start=ts[ids[0]].GetStart();end=b.FindFootprintByReference('HDMI1').FindPadByNumber('19').GetPosition();assert end==pt(128.509,97.278)
 for i in ids:
  t=ts[i];assert t.GetNetCode()==n
  if t.GetParentGroup():t.GetParentGroup().RemoveItem(t)
  b.Remove(t);t.thisown=False
 path=[start,pt(129.25,96.841),pt(129.25,97.078),pt(129.05,97.278),end]
 for i,(a,z) in enumerate(zip(path,path[1:])):
  t=k.PCB_TRACK(b);t.SetUuid(k.KIID(str(uuid.uuid5(uuid.NAMESPACE_URL,'tb/HDMI1/shell-eco/'+str(i)))));t.SetLayer(k.F_Cu);t.SetNetCode(n);t.SetWidth(200000);t.SetStart(a);t.SetEnd(z);b.Add(t)
  if g:g.AddItem(t)
def install():
 b=k.LoadBoard(str(D/'tidyboard.kicad_pcb'));rows=load(D/'fp-lib-table');maps={val(kid(a,'name')[1]):val(kid(a,'uri')[1]) for a in kids(rows,'lib')};assert NAME not in maps;sch={p:load(p)for p in D.glob('*.kicad_sch')};lib.mkdir(exist_ok=True);io=k.PCB_IO_KICAD_SEXPR();saved=set()
 for r in refs:
  f=b.FindFootprintByReference(r);id=f.GetFPIDAsString();nick,name=id.split(':');master=k.FootprintLoad(os.path.expandvars(maps[nick].replace('${KIPRJMOD}',str(D))),name);assert master;change(master,r);change(f,r);new=NAME+':'+name;master.SetFPIDAsString(new);f.SetFPIDAsString(new)
  if name not in saved:io.FootprintSave(str(lib),master);saved.add(name)
  match=[(p,s) for p,body in sch.items() for s in kids(body,'symbol') if val(prop(s,'Reference')[2])==r];assert len(match)==1;p,s=match[0];prop(s,'Footprint')[2]=q(new);save(p,sch[p])
 rows.append(['lib',['name',q(NAME)],['type',q('KiCad')],['uri',q('${KIPRJMOD}/TidyJoined.pretty')],['options','""'],['descr',q('Drawing-specific local assembly variants')]]);save(D/'fp-lib-table',rows);hdmi_aux(b);k.ZONE_FILLER(b).Fill(b.Zones());assert k.SaveBoard(str(D/'tidyboard.kicad_pcb'),b,True)
if __name__=='__main__':install()
