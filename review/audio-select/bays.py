"""Broad search for a dense, via-accessible audio cell, avoiding actual assembled bodies and board features."""
from geometry import *
from sites import boxes
from scipy.ndimage import distance_transform_edt,uniform_filter
import os
b=k.LoadBoard('hardware/lowz-select/tidyboard.kicad_pcb');reg=s.box(96,100,187,194);o=copper(b,reg,True);grid=.25;xx=np.arange(96.75,187,grid);yy=np.arange(99.75,194.5,grid);X,Y=np.meshgrid(xx,yy);arr={}
for l in ls:
 metal=[g for g,n in o[l] if not n.startswith('FILL:')];arr[l]=s.contains_xy(s.union_all(s.buffer(metal,.55)),X,Y)
for l in [0,2]:
 body=s.contains_xy(s.union_all(s.buffer([g for g,r in boxes[l]],.5)),X,Y);free=(~body)&(~arr[l]);bar=np.any([arr[v] for v in ls],axis=0);edge=(X<97.7)|(X>185.9)|(Y<101)|(Y>193);free[edge]=False;d=distance_transform_edt(free)*grid;qual=uniform_filter(free.astype(float),49)+.7*uniform_filter((free&~bar).astype(float),49)+.05*np.minimum(d,5);qual[(d<2.3)]=0;print('face',l);qual*=1-.001*np.hypot(X-110,Y-130)
 for i in range(15):
  iy,ix=np.unravel_index(qual.argmax(),qual.shape);print(round(qual[iy,ix],2),X[iy,ix],Y[iy,ix],d[iy,ix]);qual[((X-X[iy,ix])**2+(Y-Y[iy,ix])**2)<11**2]=0
