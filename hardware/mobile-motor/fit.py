"""KiCad 10 + numpy/scipy. Native 0.5mm translation/90deg rotation pad-body/courtyard trial.
Lower bound only: no existing copper/mechanical keepouts tested. Not proof for arbitrary rotations or a repack.
"""
from pathlib import Path
import pcbnew as k,numpy as np,json
from scipy.signal import correlate2d
D=Path(__file__).resolve().parent
b=k.LoadBoard(str(D.parent/'size25-six/tidyboard.kicad_pcb'));m=k.LoadBoard(str(D/'cell/motor.kicad_pcb'))
from scipy.ndimage import maximum_filter

def maps(board,x0,y0,w,h):
 masks={}
 for layer in [k.F_Cu,k.B_Cu]:
  occ=np.zeros((h,w),np.int32)
  for f in board.GetFootprints():
   if board==m and f.GetReference().startswith('TP'):continue
   c=f.GetCourtyard(layer).BBox()
   if not c.GetWidth() and f.GetLayer()==layer:c=f.GetBoundingBox(False,False)
   if not c.GetWidth():continue
   x,y=int(np.floor(2*(k.ToMM(c.GetLeft())-x0))),int(np.floor(2*(k.ToMM(c.GetTop())-y0)));X,Y=int(np.ceil(2*(k.ToMM(c.GetRight())-x0))),int(np.ceil(2*(k.ToMM(c.GetBottom())-y0)));occ[max(y,0):min(Y,h),max(x,0):min(X,w)]=1
  masks[layer]=occ
 return list(masks.values())
a=maps(b,96.9,100,183,197);z=maps(m,-.5,-.5,56,52);out=[]
for turns in range(4):
 c=sum(correlate2d(t,np.rot90(s,turns),mode='valid') for t,s in zip(a,z));y,x=np.unravel_index(c.argmin(),c.shape);out.append({'quarter_turns':turns,'zero_overlap_origins':int(np.sum(c==0)),'minimum_overlap_grid_cells':int(c.min()),'best_origin_mm':[96.9+x/2,100+y/2]})
print(json.dumps({'grid_mm':.5,'method':'Dual-face courtyard bounding boxes, raster outward, both faces, ignoring copper, service keepouts and corner rounding. Drop splice pads. Repacking NOT excluded.','results':out},indent=2))
