"""Apply two capacitor banks to a fresh copy of the native project (or integrated equivalent).
Requires KiCad 10 env. Keeps regulator compensation, clamps, vias, power pads, and ref access.
The illustrative SMT STEP files are stock KiCad packages at scale 1. Refills actual zones.
"""
from pathlib import Path
import re,uuid,sys,os
import pcbnew as k
H=Path(sys.argv[1]);sc=H/'servo12.kicad_sch';src=sc.read_text();lines=src.splitlines();board=H/'tidyboard.kicad_pcb';b=k.LoadBoard(str(board));lib='Capacitor_SMD';libdir=Path(os.environ['KICAD10_FOOTPRINT_DIR'])/(lib+'.pretty');v=lambda x,y:k.VECTOR2I(round(x*1e6),round(y*1e6));uid=lambda s:str(uuid.uuid5(uuid.NAMESPACE_URL,'urn:tidyboard:lowz:'+s));sheet='ef7b1ec0-bb4d-5e4b-b92c-f528680cdee4'
# Anchors in native board coordinates. Bottom C561 has the same polarity over its top mate.
spec={'C510':('C510','39u 50V A768KE396M1HLAE042','CP_Elec_8x6.7',(155.06011,132.86701),180,False),'C560':('C510','33u 50V A768KE336M1HLAE042','CP_Elec_8x6.7',(159.55,115.83),90,True),'C526':('C526','56u 35V EEHZK1V560P','CP_Elec_6.3x5.8',(152.87461,104.32190),180,False),'C561':('C526','56u 35V EEHZK1V560P','CP_Elec_6.3x5.8',(152.87461,104.32190),180,True)}
cloned=[]; symlib=H/'servo12.kicad_sym';st=symlib.read_text();source=dict((r,b.FindFootprintByReference(r))for r in ['C510','C526']); original={r:(f.GetValue(),f.GetFPIDAsString())for r,f in source.items()}
for r,(orig,val,fp,xy,rot,bot) in spec.items():
 oldval,oldfp=original[orig];schline=next(l for l in lines if l.startswith('(symbol (lib_id "servo12:'+orig+'"'));oldid=re.search(r'\(uuid "([\w-]+)"',schline)[1]
 if r==orig:
  sid=oldid; src=src.replace('"'+oldval+'"','"'+val+'"').replace('"'+oldfp+'"','"'+lib+':'+fp+'"');st=st.replace('"'+oldval+'"','"'+val+'"').replace('"'+oldfp+'"','"'+lib+':'+fp+'"')
 else:
  sid=uid(r);sx,sy=(147.32,114.3 if orig=='C510' else 175.26);dx=(0 if orig=='C510' else 91.44);dy=251.46-sy
  def reloc(l):
   return re.sub(r'\((at|xy) ([\d.]+) ([\d.]+)',lambda m:'('+m[1]+' '+str(round(float(m[2])+dx,3))+' '+str(round(float(m[3])+dy,3)),l)
  dup=schline.replace('"'+orig+'"','"'+r+'"').replace('"'+oldid+'"','"'+sid+'"').replace(oldval,val).replace(oldfp,lib+':'+fp);cloned.append(reloc(dup))
  indices=[i for i,l in enumerate(lines)if l.startswith('(global_label ') and ('(at 139.7 '+str(sy)+' ' in l or '(at 154.94 '+str(sy)+' ' in l)];assert len(indices)==2
  for i in indices:
   for j in [i-1,i]:cloned.append(reloc(re.sub(r'\(uuid "([\w-]+)"',lambda m:'(uuid "'+uid(r+m[1])+'"',lines[j])))
 f=k.FootprintLoad(str(libdir),fp);f.SetFPID(k.LIB_ID(lib,fp));f.SetReference(r);f.SetValue(val);f.SetSheetname(source[orig].GetSheetname());f.SetSheetfile(source[orig].GetSheetfile());f.SetPath(k.KIID_PATH('/'+sheet+'/'+sid));f.SetUuid(source[orig].m_Uuid if r==orig else k.KIID(uid(r+'_fp')));f.SetPosition(v(*xy));b.Add(f)
 if bot:f.Flip(v(*xy),k.FLIP_DIRECTION_LEFT_RIGHT)
 f.SetOrientationDegrees(rot);f.Reference().SetVisible(False);f.Value().SetVisible(False)
 for p in f.Pads():
  original_pad=source[orig].FindPadByNumber(p.GetNumber());p.SetNet(original_pad.GetNet());p.SetPinFunction(original_pad.GetPinFunction());p.SetPinType(original_pad.GetPinType())
for f in source.values():b.Remove(f)
sc.write_text(src.rstrip().removesuffix(')')+'\n'+'\n'.join(cloned)+'\n)\n');symlib.write_text(st)
def tr(net,layer,width,*pts):
 for a,c in zip(pts,pts[1:]):
  if a==c:continue
  t=k.PCB_TRACK(b);t.SetStart(v(*a));t.SetEnd(v(*c));t.SetWidth(round(width*1e6));t.SetLayer(layer);t.SetNet(b.FindNet(net));b.Add(t)
def via(net,x,y):
 t=k.PCB_VIA(b);t.SetPosition(v(x,y));t.SetDrill(300000);t.SetWidth(650000);t.SetNet(b.FindNet(net));b.Add(t)
# Local bends keep S_ISN with S_ISP and S_FB outside the new anode pad.
changes={'S_ISN':{(157.44002,117.22542):(157.2,116.45),(159.00091,117.75102):(158.4,116.45),(160.12865,117.10136):(160.2,116.45)},'S_FB':{(157.888067,120.14223):(157.888067,120.14223),(161.14758,121.23981):(160.9,121.35)}}
for t in b.GetTracks():
 if t.GetLayer()!=k.B_Cu or t.GetNetname() not in changes:continue
 for old,new in changes[t.GetNetname()].items():
  if t.GetStart()==v(*old):t.SetStart(v(*new))
  if t.GetEnd()==v(*old):t.SetEnd(v(*new))
# Short fanout adjacent to the local input barrels. Keep current out of the sense pair.
for t in b.GetTracks():
 if t.GetLayer()==k.B_Cu and t.GetNetname()=='S_FB' and t.GetStart()==v(157.888067,120.14223):t.SetStart(v(158.8,121.35))
tr('S_FB',k.B_Cu,.2,(157.888067,120.14223),(157.89,120.64),(158.14,121.105),(158.40,121.35),(158.8,121.35))
via('+PACK_RUN',162.3,117.56);tr('+PACK_RUN',k.B_Cu,.65,(162.3,117.56),(159.85,117.56));tr('+PACK_RUN',k.In2_Cu,.65,(157.50375,121.93661),(162.3,117.56))
# Make a local detour around the bottom output-bank anode. No differential pair moves.
for t in b.GetTracks():
 if t.GetLayer()!=k.B_Cu or t.GetNetname()!='VBUS_EN':continue
 if t.GetStart()==v(154.47233,106.53125):t.SetEnd(v(155,107))
 elif t.GetStart()==v(157.54897,104.41875):t.SetStart(v(159.0873,105.5627))
tr('VBUS_EN',k.B_Cu,.2,(155,107),(157.65,107),(159.0873,105.5627))
for net,x in [('S_PRE',155.57461),('GND',150.17461)]:
 for dx in (-.52,.52):
  p=(x+dx,106.00);via(net,*p)
  for layer in (k.F_Cu,k.B_Cu):tr(net,layer,.52,(x+dx,104.32190),p)
k.ZONE_FILLER(b).Fill(b.Zones());k.SaveBoard(str(board),b)
