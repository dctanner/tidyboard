"""Add the fitted AON-only dry-contact socket for physical PARK proof; no remote power or raw-side ground."""
from pathlib import Path
import uuid,os,pcbnew as k
uid=lambda n:str(uuid.uuid5(uuid.NAMESPACE_URL,'mobile7/park-port/'+n))
parts=[('R938','4.70k','RC0603FR-074K7L','Resistor_SMD:R_0603_1608Metric',('G9_AON5','PARK_EXC'),(216,180)),('J945','PARK PROOF • dry loop ONLY','B2B-PH-K-S(LF)(SN)','Connector_JST:JST_PH_B2B-PH-K_1x02_P2.00mm_Vertical',('PARK_EXC','PARK_PROOF'),(216.8,185.5))]
def sch(text,root,sheet,dst):
 syms='';lib='';instances=''
 for i,(r,v,mp,fp,ns,_) in enumerate(parts):
  x=280+i*85;y=360; pref=r[0];sym=f'(symbol "ParkProof:{r}" (pin_names (offset 0.6)) (in_bom yes)(on_board yes)(property "Reference" "{pref}" (at 0 6 0)(effects(font(size 1 1))))(property "Value" "{v}"(at 0 4 0)(effects(font(size 1 1))))(symbol "{r}_0_1" (rectangle(start -5 2.54)(end 5 -2.54)(stroke(width .2)(type default))(fill(type none))))(symbol "{r}_1_1" (pin passive line(at -7.62 0 0)(length 2.62)(name "1"(effects(font(size 1 1))))(number "1"(effects(font(size 1 1)))))(pin passive line(at 7.62 0 180)(length 2.62)(name "2"(effects(font(size 1 1))))(number "2"(effects(font(size 1 1)))))))';syms+=sym+'\n';lib+=sym.replace('ParkProof:','')+'\n'
  # Place on schematic grid for ERC (all coordinates multiples of 1.27).
  x=round(x/1.27)*1.27;y=round(y/1.27)*1.27
  instances+=f'(symbol(lib_id "ParkProof:{r}")(at {x:.2f} {y:.2f} 0)(unit 1)(in_bom yes)(on_board yes)(uuid {uid(r)})'
  for j,(key,val) in enumerate([('Reference',r),('Value',v),('MPN',mp),('Footprint',fp)]):instances+=f'(property "{key}" "{val}"(at {x:.2f} {y-6+2*j:.2f} 0)(effects(font(size 1 1))'+('(hide yes)' if j>=2 else '')+'))'
  instances+=f'(instances(project "tidyboard"(path "/{root}/{sheet}"(reference "{r}")(unit 1)))))\n'
  for j,n in enumerate(ns):
   sgn=2*j-1;e=x+sgn*11.43;instances+=f'(wire(pts(xy {x+sgn*7.62:.2f} {y:.2f})(xy {e:.2f} {y:.2f}))(stroke(width 0)(type default))(uuid {uid(r+str(j)+"w")}))\n(global_label "{n}"(shape passive)(at {e:.2f} {y:.2f} {180 if j==0 else 0})(effects(font(size .85 .85))(justify {"right" if j==0 else "left"}))(uuid {uid(r+str(j)+"l")}))\n'
 (dst/'ParkProof.kicad_sym').write_text('(kicad_symbol_lib(version 20241209)(generator kicad_symbol_editor)'+lib+')\n');return text.replace('(lib_symbols ','(lib_symbols '+syms,1).rstrip()[:-1]+instances+')\n'
def pcb(b,sheet,net,pt):
 for r,v,mp,fp,ns,xy in parts:
  lib,name=fp.split(':');f=k.FootprintLoad(str(Path(os.environ['KICAD10_FOOTPRINT_DIR'])/(lib+'.pretty')),name);f.SetFPID(k.LIB_ID(lib,name));f.SetReference(r);f.SetValue(v);f.SetPath(k.KIID_PATH('/'+sheet+'/'+uid(r)));f.SetBoardOnly(False);b.Add(f);f.SetPosition(pt(*xy));f.SetOrientationDegrees(90 if r=='J945' else 0);f.Reference().SetVisible(False);f.Value().SetVisible(False);field=k.PCB_FIELD(f,k.FIELD_T_USER,'MPN');field.SetText(mp);field.SetVisible(False);field.SetPosition(f.GetPosition());f.Add(field)
  for j,n in enumerate(ns):p=f.FindPadByNumber(str(1+j));p.SetPinFunction(str(1+j));p.SetPinType('passive');p.SetNet(net(n))
