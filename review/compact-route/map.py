"""Public schematic-like XY map from real native placements / actual fitted STEP
bounds. Top view through board on BOTH panels (not a mirrored bottom view).
"""
from pathlib import Path
import json,gzip,math,html,sys
D=Path(__file__).resolve().parent/'native';parts=['base','bay','bay-increment'];c=json.loads((D/'comparison.json').read_bytes());s=['<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1155 830" role="img" aria-label="Three board footprints with fitted bodies, and retired F201 bay">','<rect width="1155" height="830" fill="#f4f6f1"/><style>text{font-family:sans-serif;fill:#16334a}.title{font-weight:bold}.note{font-size:12px}</style>','<text x="20" y="32" font-size="24" class="title">Fitted placement · two faces at one scale</text><text x="20" y="55" class="note">XY STEP body bounding boxes; electronics visible through laminate on lower row. Purple dashed window = removed F201 courtyard (119.22 mm²).</text>'];scale=3.37;X0,Y0=96.9,100.;
for col,tag in enumerate(parts):
 rows=json.loads(gzip.decompress((D/tag/'solid-fit.json.gz').read_bytes()))['occurrence_boxes_xyz_y_up_mm'];import csv,io
 poses={r['ref']:r for r in csv.DictReader(io.StringIO(gzip.decompress((D/tag/'per-ref.csv.gz').read_bytes()).decode()))};WH=c[tag]['outline_wh'];x0=25+col*381;Y=[95,467];s.append(f'<text x="{x0}" y="80" class="title" font-size="15">{tag} · {WH[0]:.2f} × {WH[1]:.2f} mm</text>')
 for side,y0 in zip(('top','bottom'),Y):
  s.append(f'<rect x="{x0}" y="{y0}" width="{WH[0]*scale:.3f}" height="{WH[1]*scale:.3f}" rx="{2.5*scale}" fill="#eeefea" stroke="#415d68" stroke-width="2"/>');pr=[]
  for r,(lo,hi) in rows.items():
   if poses[r]['side']!=side:continue
   x=x0+(lo[0]-X0)*scale;y=y0+(-hi[1]-Y0)*scale;w=(hi[0]-lo[0])*scale;h=(hi[1]-lo[1])*scale;color='#a8bcb4';fg='#709185'
   if r=='MODULE1':color='#c9cee3';fg='#6e82a0'
   if r in ('D301','R301','Q201'):color='#f29e4a';fg='#913907'
   if r in ('J201','K301','R201','Q900'):color='#7cb5ba';fg='#165765'
   pr.append((w*h,f'<rect x="{x:.3f}" y="{y:.3f}" width="{w:.3f}" height="{h:.3f}" fill="{color}" stroke="{fg}" stroke-width="0.65"><title>{r}</title></rect>'))
  for _,line in sorted(pr,reverse=True):s.append(line)
  x=x0+(166.135-X0)*scale;y=y0+(162.705-Y0)*scale;s.append(f'<rect x="{x:.3f}" y="{y:.3f}" width="{7.23*scale}" height="{16.49*scale}" fill="none" stroke="#9c21a2" stroke-dasharray="4 2" stroke-width="2"/>');s.append(f'<text x="{x0+5}" y="{y0+15}" class="title" font-size="12">{side.upper()}</text>')
s.append('<text x="22" y="821" class="note">Orange: R301/D301/Q201. Blue-green: J201/K301/R201/Q900. Gray-blue: installed CM5. Fitted bounds are not current capacity, safe access or exact silhouettes.</text></svg>');(D/'placement.svg').write_text('\n'.join(s)+'\n')
