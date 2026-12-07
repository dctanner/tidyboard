"""Upgrade trial 39/33 dry polymer stage to same-series 33+33 hybrid plus 10u MLCC.
Usage: KiCad 10 Python input-hybrid.py PROJECT_DIR [C562_X C562_Y ANGLE]
Refills all copper. New C562 reuses existing C511 50V X7R exact assembly model/lands.
"""
from pathlib import Path
import re,sys,os,uuid
import pcbnew as k
H=Path(sys.argv[1]);coord=list(map(float,sys.argv[2:])) or [161.25,120.0,-90];x,y,angle=coord;sc=H/'servo12.kicad_sch';sl=H/'servo12.kicad_sym';board=H/'tidyboard.kicad_pcb';b=k.LoadBoard(str(board));label='33u 50V EEHZA1H330XP';lib='Capacitor_SMD';new='CP_Elec_6.3x7.7';sr=sc.read_text();st=sl.read_text();uid=lambda s:str(uuid.uuid5(uuid.NAMESPACE_URL,'urn:tidyboard:lowz:'+s));v=lambda x,y:k.VECTOR2I(round(x*1e6),round(y*1e6))
oldparts={r:b.FindFootprintByReference(r) for r in ['C510','C560']}
for ref,o in oldparts.items():
 assert o.GetFPIDAsString()==lib+':CP_Elec_8x6.7';f=k.FootprintLoad(str(Path(os.environ['KICAD10_FOOTPRINT_DIR'])/(lib+'.pretty')),new);f.SetFPID(k.LIB_ID(lib,new));f.SetReference(ref);f.SetValue(label);f.SetSheetname(o.GetSheetname());f.SetSheetfile(o.GetSheetfile());f.SetPath(o.GetPath());f.SetUuid(o.m_Uuid);f.SetPosition(o.GetPosition());b.Add(f)
 if o.IsFlipped():f.Flip(f.GetPosition(),k.FLIP_DIRECTION_LEFT_RIGHT)
 f.SetOrientationDegrees(o.GetOrientationDegrees());f.Reference().SetVisible(False);f.Value().SetVisible(False)
 for p in f.Pads():
  op=o.FindPadByNumber(p.GetNumber());p.SetNet(op.GetNet());p.SetPinFunction(op.GetPinFunction());p.SetPinType(op.GetPinType())
 sr=sr.replace('"'+o.GetValue()+'"','"'+label+'"');st=st.replace('"'+o.GetValue()+'"','"'+label+'"')
for o in oldparts.values():b.Remove(o)
sr=sr.replace(lib+':CP_Elec_8x6.7',lib+':'+new);st=st.replace(lib+':CP_Elec_8x6.7',lib+':'+new);sl.write_text(st)
lines=sr.splitlines();base=next(l for l in lines if l.startswith('(symbol (lib_id "servo12:C511"'));orig=re.search(r'\(uuid "([\w-]+)"',base)[1];sid=uid('C562');s2=base.replace('"C511"','"C562"').replace(orig,sid);dy=251.46-114.30;dx=91.44
mov=lambda l:re.sub(r'\((at|xy) ([\d.]+) ([\d.]+)',lambda m:'('+m[1]+' '+str(round(float(m[2])+dx,3))+' '+str(round(float(m[3])+dy,3)),l)
dup=[mov(s2)];ind=[i for i,l in enumerate(lines) if l.startswith('(global_label ')and ('(at 231.14 114.3 ' in l or '(at 246.38 114.3 ' in l)];assert len(ind)==2
for i in ind:
 for j in (i-1,i):dup.append(mov(re.sub(r'\(uuid "([\w-]+)"',lambda m:'(uuid "'+uid('C562'+m[1])+'"',lines[j])))
sc.write_text(sr.rstrip().removesuffix(')')+'\n'+'\n'.join(dup)+'\n)\n');old=b.FindFootprintByReference('C511');f=k.Cast_to_FOOTPRINT(old.Duplicate(False));f.SetReference('C562');f.SetUuid(k.KIID(uid('fp-C562')));f.SetPath(k.KIID_PATH(old.GetPath().AsString().rsplit('/',1)[0]+'/'+sid));b.Add(f);f.SetOrientationDegrees(angle);f.SetPosition(v(x,y))
# Strap the supplemental MLCC to the same local feed/transition as C560.
t=k.PCB_TRACK(b);t.SetStart(v(161.25,118.525));t.SetEnd(v(162.3,117.56));t.SetWidth(520000);t.SetLayer(k.F_Cu);t.SetNet(b.FindNet('+PACK_RUN'));b.Add(t)
k.ZONE_FILLER(b).Fill(b.Zones());k.SaveBoard(str(board),b)
