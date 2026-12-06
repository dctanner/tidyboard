# VCD0009A 4230162/A LAND PATTERN p24. Measured orthogonal/cubic drawing paths, R.05 rounded corners.
import json
shapes=json.loads((Path(__file__).parent/'VCD0009A-lands.json').read_text());anc=[(-.89,-.72),(0,.41),(-.75,1.0),(-.25,1.15),(.25,1.15),(.75,1.),(.74,-.78),(-.25,-.98),(.175,-.135)];f='(footprint "VCD0009A" (version 20241229)(generator pcbnew)(layer "F.Cu")(attr smd)'+fp[fp.index('(property'):fp.index('(fp_rect')];f+='(fp_rect(start -1.30 -1.25)(end 1.30 1.25)'+stroke+'(fill none)(layer "F.Fab"))(fp_rect(start -1.8 -1.75)(end 1.8 1.75)'+stroke+'(fill none)(layer "F.CrtYd"))';
for i,(cx,cy) in enumerate(anc,1):
 pts=''.join(f'(xy {x-cx:.4f} {y-cy:.4f})' for x,y in shapes[str(i)]);f+=f'(pad "{i}" smd custom (at {cx} {cy})(size .07 .07)(layers "F.Cu" "F.Paste" "F.Mask")(options(clearance outline)(anchor rect))(primitives(gr_poly(pts {pts})(width 0)(fill yes))))'
f+='(model "${KIPRJMOD}/mechanical/VCD0009A-envelope.step"(offset(xyz 0 0 0))(scale(xyz 1 1 1))(rotate(xyz 0 0 0))))\n';(lib/'VCD0009A.kicad_mod').write_text(f.replace('"RDG0025A"','"VCD0009A"'))
VC='SS_CABLE_SUPPLY';VF='SS_BOOST_FB';add('U508','TPSM81033VCDR','CompactPower:VCD0009A',[(str(i),name,n,'power_out' if i==7 else 'passive')for i,(name,n) in enumerate(zip('PVIN GND EN MODE PG FB VOUT AVIN SW'.split(),[V,G,V,V,None,VF,VC,V,None]),1)],146.2,111.45,0,'F');two('C508','10u 16V X5R','Capacitor_SMD:C_0805_2012Metric',V,G,143.50,111.3,-90,'F','GRM21BR61C106KE15L');two('C509','47u 10V X5R',C,VC,G,149.1,111.4,-90,'F','GRM31CR61A476ME15L');two('R508','78.7k 0.1%',A,VC,VF,147.5,114.05,180,'F','RT0402BRD0778K7L');two('R509','10.0k 0.1%',A,VF,G,145.4,114.05,180,'F','RT0402BRD0710KL')
for fn,cl in [('usb31.kicad_sch',['67.31 11.43','27.94 41.91']),('usb-argo.kicad_sch',['139.7 185.42','231.14 185.42','322.58 200.66'])]:
 lines=(base/fn).read_text().splitlines();changes=0
 for i,l in enumerate(lines):
  if l.startswith('(global_label "+5V"') and any('(at '+c+' 180)' in l for c in cl):lines[i]=l.replace('global_label "+5V"','global_label "'+VC+'"');changes+=1
 assert changes==len(cl);(dst/fn).write_text('\n'.join(lines)+'\n')
