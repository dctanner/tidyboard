"""Rendered PNG, not STEP bounding-box projection. Include every nonzero alpha pixel, shadows and plugs included, in the margin test."""
import json,sys,hashlib
from pathlib import Path
from PIL import Image
m=Path(sys.argv[1]);rows={};h=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
for side in ('top','bottom'):
 p=m/f'angled-{side}.png';im=Image.open(p);assert im.mode=='RGBA';a=im.getchannel('A');assert a.getextrema()==(0,255);x,y,r,b=a.getbbox();w,l=im.size;mg=[x,y,w-r,l-b];assert min(mg)>=16 and r-x>w*.5 and b-y>l*.5,(side,mg);rows[side]=dict(image_sha256=h(p),actual_px=[w,l],all_nonzero_alpha_bounds_half_open=[x,y,r,b],left_top_right_bottom_margin_px=mg)
(m/'views-margin.json').write_text(json.dumps(dict(assembly_overlay_sha256=h(m/'assembled.kicad_pcb'),rotation='32,0,-22; native top and bottom sides',zoom=.58,gate='>=16 px background all around every nonzero-alpha pixel, includes shadows',views=rows),indent=2)+'\n')
