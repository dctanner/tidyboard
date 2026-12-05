#!/usr/bin/env python3
"""Quasi-static 2-D finite-volume odd mode estimation, mm. NOT a fab field-solver result.
One trace at 1 V against a virtual midpoint 0 V (partner -1 V); repeat in vacuum.
Zdiff=2/(c sqrt(Codd*Codd0)). Interface-fitted orthogonal mesh; finite lateral box.
"""
import math
import numpy as np
from scipy.sparse import coo_matrix
from scipy.sparse.linalg import spsolve


def mesh(breaks, fine, graded=False):
    pts=[0.0]
    for start,end in zip(breaks,breaks[1:]):
        n=math.ceil((end-start)/(fine if not graded or end<=.8 else 4*fine));pts.extend(np.linspace(start,end,n+1)[1:])
    return np.array(pts)

def odd(layer,width,gap,step,box):
    outer=layer=='outer'; h=.0994 if outer else .1088; t=.035 if outer else .0152
    # y=0 L2 (outer trace) or L4 (inner trace); actual nearest L4 is +5V.
    high=h+t+(box if outer else .55); x1=gap/2; x2=x1+width
    x=mesh([0,x1,x2,.8,box],step,True)
    y=mesh(sorted(set([0,h,h+t,high]+([h+.03048,h+t+.01524,.8] if outer else []))),step,True)
    # Permittivity per cell. Over-mask simplified to stepped rectangle (no meniscus).
    xc=(x[:-1]+x[1:])/2;yc=(y[:-1]+y[1:])/2;X,Y=np.meshgrid(xc,yc)
    if outer:
        eps=np.where(Y<h,4.1,np.where(Y<h+np.where((X>x1)&(X<x2),t+.01524,.03048),3.8,1.))
    else: eps=np.where(Y<h+t,4.16,4.6)
    xx,yy=np.meshgrid(x,y);metal=(xx>=x1-1e-12)&(xx<=x2+1e-12)&(yy>=h-1e-12)&(yy<=h+t+1e-12)
    fixed=metal.copy();fixed[[0,-1],:]=True;fixed[:,[0,-1]]=True; nodes=np.arange(xx.size).reshape(xx.shape)
    def cap(er):
        # Sum half-cells on either side of each flux link. Endpoints lie on boundaries.
        ew=er*np.diff(y)[:,None]/np.diff(x)[None,:]/2; ns=er*np.diff(x)[None,:]/np.diff(y)[:,None]/2
        ew=np.pad(ew,((1,0),(0,0)))+np.pad(ew,((0,1),(0,0)));ns=np.pad(ns,((0,0),(1,0)))+np.pad(ns,((0,0),(0,1)))
        a=np.r_[nodes[:,:-1].ravel(),nodes[:-1,:].ravel()];b=np.r_[nodes[:,1:].ravel(),nodes[1:,:].ravel()];v=np.r_[ew.ravel(),ns.ravel()]
        K=coo_matrix((np.r_[v,v,-v,-v],(np.r_[a,b,a,b],np.r_[a,b,b,a])),shape=(xx.size,xx.size)).tocsr();free=~fixed.ravel();u=metal.astype(float).ravel();u[free]=spsolve(K[free][:,free],-(K@u)[free]);return (K@u)[metal.ravel()].sum()*8.8541878128e-12
    c0=cap(np.ones_like(eps));cm=cap(eps);return 2/(299792458*math.sqrt(c0*cm))

if __name__=='__main__':
    print('layer,width_mm,gap_mm,target_ohm,step_um,side_box_mm,screen_ohm')
    for l,w,z in [('outer',.109,100),('outer',.142,90),('L3',.142,100),('L3',.242,90)]:
        for step,box in [(.010,2),(.005,2),(.005,3),(.0025,3)]:print(f'{l},{w},0.152,{z},{step*1000},{box},{odd(l,w,.152,step,box):.2f}',flush=True)
