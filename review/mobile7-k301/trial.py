#!/usr/bin/env python3
"""Create the rejected G6RN-1 mobile inspection project in a NEW directory. No release population changes."""
import hashlib, pathlib, shutil, sys, traceback
sys.excepthook = lambda typ, exc, tb: (print(typ, exc, flush=True), traceback.print_tb(tb))
import pcbnew as k

D = pathlib.Path(__file__).resolve().parent
ROOT = D.parents[1]
W = pathlib.Path(sys.argv[1]).resolve()
if W.exists() or W.is_relative_to(ROOT/'hardware'):
    raise SystemExit('requires new scratch directory outside hardware')
src = ROOT/'hardware/size25-six'
if hashlib.sha256((src/'tidyboard.kicad_pcb').read_bytes()).hexdigest() != 'fc8a07c546285d876cad1a3d0f1eba0ed5c3009cfdfbfa03d3549a4eac1c081a':
    raise SystemExit('review the changed placement/routing base before replay')
shutil.copytree(ROOT/'hardware', W/'hardware')
d = W/'hardware/size25-six'
shutil.copytree(D/'RelayMobile.pretty', d/'RelayMobile.pretty')
# Mirror datasheet underside once in footprint. In schematic, 2=common, 4=rest.
sch = d/'battery.kicad_sch'; s = sch.read_text()
sym = s[s.index('(symbol "Battery:Relay"'):s.index(' (symbol "Battery:XT60"')]
sym = sym.replace('Battery:Relay','RelayMobile:G6RN').replace('"Relay_','"G6RN_').replace('"Value" "Relay"','"Value" "G6RN"')
map_pin={'A1':'1', 'A2':'5','11':'2','12':'4','14':'3'}
for a,z in map_pin.items(): sym = sym.replace(f'(number "{a}"', f'(number "{z}"')
(d/'RelayMobile.kicad_sym').write_text('(kicad_symbol_lib (version 20241209) (generator kicad_symbol_editor) '+sym.replace('"RelayMobile:G6RN"','"G6RN"')+')\n')
s = s.replace('(lib_symbols ','(lib_symbols '+sym+' ',1).replace('(lib_id "Battery:Relay")','(lib_id "RelayMobile:G6RN")').replace('Relay_THT:Relay_SPDT_Omron_G2RL-1-E','RelayMobile:G6RN-1').replace('G2RL-1-E DC12','G6RN-1 DC12').replace('82 Ω / 0.5 W','160 Ω / 0.5 W')
sch.write_text(s)
for lib,kind in [('fp','pretty'),('sym','kicad_sym')]:
    t = d/(lib+'-lib-table'); t.write_text(t.read_text().rstrip()[:-1]+' (lib (name "RelayMobile")(type "KiCad")(uri "${KIPRJMOD}/RelayMobile.'+kind+'")(options "")(descr "engineering trial only"))\n)\n')
bpath=d/'tidyboard.kicad_pcb'; b=k.LoadBoard(str(bpath)); old=b.FindFootprintByReference('K301'); f=k.FootprintLoad(str(d/'RelayMobile.pretty'),'G6RN-1'); f.SetFPID(k.LIB_ID('RelayMobile','G6RN-1')); f.SetReference('K301');f.SetValue('G6RN-1 DC12'); f.SetPath(old.GetPath()); f.SetSheetname(old.GetSheetname()); f.SetSheetfile(old.GetSheetfile()); f.Reference().SetVisible(False)
vec=lambda xy:k.VECTOR2I(*(round(x*1e6) for x in xy)); xy=lambda p:(p.x/1e6,p.y/1e6)
for oldnum,newnum in map_pin.items():
    p=old.FindPadByNumber(oldnum); q=f.FindPadByNumber(newnum);q.SetNet(p.GetNet());q.SetPinType('passive');q.SetPinFunction(p.GetPinFunction())
b.Remove(old); b.Add(f); f.SetOrientationDegrees(-90); f.SetPosition(vec((163.09,187.45))); b.FindFootprintByReference('R301').SetValue('160 Ω / 0.5 W')
from route import apply
retained = apply(b,f,D/'routes.json')
k.ZONE_FILLER(b).Fill(b.Zones()); k.SaveBoard(str(bpath),b)
print(bpath)
