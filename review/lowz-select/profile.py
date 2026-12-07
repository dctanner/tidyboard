"""Two real assembly STEPs in one fixed orthographic camera. Project every tessellated face, union (not drawings of bounding boxes). Only hashes/calibration go to Git."""
from pathlib import Path
import sys,json,hashlib,subprocess,os
P,M=map(Path,sys.argv[1:3]);H=lambda p:hashlib.sha256(p.read_bytes()).hexdigest();px=12; frame=(1280,640);xorg,zorg=92.,24.;xy=lambda x,z: (int(round(50+(x-xorg)*px)),int(round(35+(zorg-z)*px)))
if len(sys.argv)==3:
 import numpy as np
 from build123d import import_step
 for label,root in [('before',P),('after',M)]:
  src=root/'native-all.step';receipt=json.loads((root/'solid.json').read_bytes());assert H(src)==receipt['step_sha256'];out=[]
  for obj in import_step(src).children:
   vs,tr=obj.tessellate(.04,.15);v=np.array([xy(q.X,q.Z) for q in vs],dtype=np.int16);out.append(v[np.array(tr,dtype=int)])
  np.save(M/(label+'-xz.npy'),np.concatenate(out))
 subprocess.run(['/usr/bin/python3',__file__,str(P),str(M),'draw'],check=True)
else:
 import struct,ast
 from PIL import Image,ImageDraw,ImageFont
 def font(n):return ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf',n)
 def scene(mask,title):
  im=Image.new('RGB',frame,'#f9faf7');d=ImageDraw.Draw(im)
  for z in range(-20,21,5):
   y=xy(0,z)[1];d.line((52,y,1235,y),fill='#d6dbdc');d.text((3,y-8),str(z),fill='#343e4a',font=font(14))
  im.paste('#394655',mask=mask);d.rectangle((*xy(96.9,1.5534),*xy(186.72,-.085)),fill='#2c8667');d.text((60,0),title,font=font(20),fill='#132837');d.text((60,610),'Orthographic X–Z  |  board X increases right  |  Y collapsed  |  12 pixels/mm  |  green: carrier edge',font=font(17),fill='#132837');return im
 ims=[]; masks=[]
 for label,root in [('before',P),('after',M)]:
  mask=Image.new('1',frame);d=ImageDraw.Draw(mask)
  with (M/(label+'-xz.npy')).open('rb') as f:
   assert f.read(8)==b'\x93NUMPY\x01\x00'; hdr=ast.literal_eval(f.read(struct.unpack('<H',f.read(2))[0]).decode());assert hdr['descr']=='<i2' and hdr['shape'][1:]==(3,2) and not hdr['fortran_order']; data=f.read();assert len(data)==12*hdr['shape'][0]
  for tri in struct.iter_unpack('<6h',data):d.polygon(tri,fill=1)
  masks.append(mask);r=json.loads((root/'solid.json').read_bytes());span=[min(a[0][2] for a in r['boxes'].values()),max(a[1][2] for a in r['boxes'].values())];im=scene(mask,f'{label.upper()}    {r["native_sha256"][:12]}    Z {span[0]:+.3f} to {span[1]:+.3f} mm');im.save(M/('profile-'+label+'.png'));ims.append(im)
 both=Image.new('RGB',(1280,1280));both.paste(ims[0]);both.paste(ims[1],(0,640));both.save(M/'profile-comparison.png')
 (M/'camera.json').write_text(json.dumps(dict(frame_px=frame,pixels_per_mm=px,projection='orthographic XZ looking along board Y; silhouettes of triangulated STEP, 0.04 mm deflection',xy_pixel_at_x92_z24=[50,35],board_x_mm=[96.9,186.72],seating_planes_z_mm=[-.085,1.5534],source_sha256=[H((r/'native-all.step')) for r in (P,M)]),indent=2)+'\n')
