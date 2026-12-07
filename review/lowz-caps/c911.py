"""Apply to cc078f3 once; KiCad 10 footprint library required. No conductor edits."""
from pathlib import Path
import os
H=Path(__file__).resolve().parents[2]/'hardware/compact-bias';old='CP_Radial_D10.0mm_P5.00mm';new='RYHT_D10_L12_P5';original='Capacitor_THT:'+old;target='Bias:'+new;v='1000u 25V RYHT screened';m='${KIPRJMOD}/mechanical/Honor-RYHT25V1000UF10x12.step'; mold='${KICAD10_3DMODEL_DIR}/Capacitor_THT.3dshapes/'+old+'.step'
def spec(t):return t.replace('height=16mm','height=12mm').replace('height 16mm','height 12mm').replace(mold,m)
p=Path(os.environ['KICAD10_FOOTPRINT_DIR'])/'Capacitor_THT.pretty'/(old+'.kicad_mod');(H/'Bias.pretty'/(new+'.kicad_mod')).write_text(spec(p.read_text()).replace('"'+old+'"','"'+new+'"'))
for fn in ['guard.kicad_sch','GuardSymbols.kicad_sym','tidyboard.kicad_pcb']:
 p=H/fn;t=p.read_text();assert original in t and '1000u 25V LOW ESR' in t
 if fn.endswith('pcb'):
  a=t.index('\n\t(footprint "'+original);b=t.index('\n\t)',a);t=t[:a]+spec(t[a:b])+t[b:];assert m in t
 p.write_text(t.replace(original,target).replace('1000u 25V LOW ESR',v))
