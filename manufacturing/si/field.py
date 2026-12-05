#!/usr/bin/env python3
"""Quasi-static odd-mode 2-D FEM. Units mm; fixed centre pitch; trapezoid specified at mid-height.
Triangular affine elements conform to metal faces and dielectric/mask steps. No fit to an impedance table.
"""
import csv, math, sys
import numpy as np
from scipy.sparse import coo_matrix
from scipy.sparse.linalg import spsolve

def solve(layer,w,pitch,coplanar=3.,etch=0.,delta=.016,step=.005,hscale=1.,erscale=1.,box=2.):
    outer=layer=='outer'; void=layer=='inner-void'; t=.035 if outer else .0152;h=(.0994 if outer else .1088)*hscale
    if void:h+=.55*hscale+.0152 # exposed L5 only in the infinite-wide L4 cutout limit; finite launch not a uniform line
    # x at trace edges, at the outermost adjacent pour (if present), and on box boundary.
    # Nominal coplanar gap is between MID-height edges of two etched conductors.
    w+=etch; left=(pitch-w)/2;right=left+w
    side=min((pitch+w-etch)/2+coplanar-etch/2,box)
    xanchors=np.unique([0,left,right,side,box]); yanchors=np.unique([0,h,h+t,*([h+.03048,h+t+.01524,box] if outer else [h+t+.55*hscale])]);
    def grid(a,axis):
        # grade progressively away from conductors, fixed interfaces remain nodes
        extra=[.55,.9] if axis=='x' else [h-.07,h+.14,h+.32];a=sorted(set(a)|{q for q in extra if a[0]<q<a[-1] and min(abs(a-q))>.002});out=[a[0]]
        for a,b in zip(a,a[1:]):
            m=(a+b)/2;far=(m>.9 if axis=='x' else m>h+.32); mid=(m>.55 if axis=='x' else m>h+.14);dx=step*(5 if far else 2.5 if mid else 1);out.extend(np.linspace(a,b,max(1,math.ceil((b-a)/dx))+1)[1:]);
        return np.array(out)
    x=grid(xanchors,'x');y=grid(yanchors,'y');u,v=np.meshgrid(x,y)
    # Warp each horizontal row piecewise-affinely. Wider trace at laminate and narrower at foil top.
    xx=u.copy()
    for i,Y in enumerate(y):
        f=np.clip((Y-h)/t,0.,1.);d=(.5-f)*delta/2
        moved=np.array([0 if z==0 else box if z==box else z-d if z==left or z==side else z+d for z in xanchors]);xx[i]=np.interp(x,xanchors,moved)
    id=np.arange(u.size).reshape(u.shape);a=id[:-1,:-1].ravel();b=id[:-1,1:].ravel();c=id[1:,1:].ravel();e=id[1:,:-1].ravel();tri=np.vstack([np.c_[a,b,c],np.c_[a,c,e]]);X=xx.ravel()[tri];Y=v.ravel()[tri];area=((X[:,1]-X[:,0])*(Y[:,2]-Y[:,0])-(Y[:,1]-Y[:,0])*(X[:,2]-X[:,0]))/2;assert np.min(area)>0
    dx=np.roll(X,-1,axis=1)-np.roll(X,-2,axis=1);dy=np.roll(Y,-1,axis=1)-np.roll(Y,-2,axis=1);K=(dx[:,:,None]*dx[:,None,:]+dy[:,:,None]*dy[:,None,:])/(4*area[:,None,None]);
    midx=u.ravel()[tri].mean(1);midy=Y.mean(1);under=((midx>left)&(midx<right))|(midx>side)
    if outer:er=np.where(midy<h,4.1*erscale,np.where(midy<h+np.where(under,t+.01524,.03048),3.8,1.))
    else:er=np.where((midy<h+t)&((midy>=.55*hscale) if void else True),4.16,4.6)*erscale
    trace=(u>=left)&(u<=right)&(v>=h)&(v<=h+t);fixed=trace|((u>=side)&(v>=h)&(v<=h+t));fixed[[0,-1],:]=True;fixed[:,[0,-1]]=True;free=~fixed.ravel();R=np.broadcast_to(tri[:,:,None],K.shape).ravel();C=np.broadcast_to(tri[:,None,:],K.shape).ravel()
    def cap(eps):
        A=coo_matrix(((eps[:,None,None]*K).ravel(),(R,C)),shape=(u.size,u.size)).tocsr(); V=trace.astype(float).ravel();V[free]=spsolve(A[free][:,free],-(A@V)[free]);return V@(A@V)*8.8541878128e-12
    return 2/(299792458*math.sqrt(cap(np.ones_like(er))*cap(er)))

if __name__=='__main__':
    wr=csv.writer(sys.stdout,lineterminator='\n');wr.writerow('family layer artwork_width_mm pitch_mm cp_gap_mm midwidth_bias_mm base_minus_top_mm h_scale dk_scale mesh_um box_mm Zdiff_ohm'.split())
    for family,layer,w,p,side in [('service-new','outer',.138,.294,.5),('usb-pcie-open','outer',.142,.294,3),('usb-pcie-close','outer',.142,.294,.1015),('hdmi-open','outer',.109,.261,3),('hdmi-close','outer',.109,.261,.1015),('legacy-HS-L3','inner',.242,.394,.1015),('legacy-HS-L3-open','inner',.242,.394,3),('SS-mux-L3','inner',.142,.294,.1015),('SS-mux-L3-open','inner',.142,.294,3),('legacy-L3-cutout','inner-void',.242,.394,.1015),('mux-L3-cutout','inner-void',.142,.294,.1015),('J530-L6','outer',.160,.400,.20),('J530-L1','outer',.200,.500,3),('J530-split','outer',.200,1.900,3),('SS-L1-launch','outer',.142,.354,.20)]:
        # Fab must confirm simultaneous controls; +/-15um etch, +/-5% pressed dielectric, +/-3% Dk are screening corners, not a supplier guarantee.
        for etch,taper,hs,dk,step,box in [(0,0,1,1,.005,2),(0,.016,1,1,.005,2),(0,.016,1,1,.0025,2),(0,.016,1,1,.005,3),(-.015,.024,1.05,.97,.005,2),(.015,.008,.95,1.03,.005,2),(-.20*w,.024,1.05,.97,.005,2),(.20*w,.008,.95,1.03,.005,2)]:
            if layer!='outer':taper/=2
            z=solve(layer,w,p,side,etch,taper,step,hs,dk,box);wr.writerow([family,layer,w,p,side,etch,taper,hs,dk,step*1000,box,f'{z:.3f}']);sys.stdout.flush()
