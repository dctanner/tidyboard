#!/usr/bin/env python3
"""Quasi-static rectangular differential microstrip estimate, NOT fab/TDR qualification.
Requires NumPy/SciPy. Odd symmetry: 0 V at x=0 and reference plane, +1/-1 V lines.
C'=electric flux into the +1 V strip (odd-mode, per unit length). Repeat with eps=1
for C0; Zdiff=2/(c*sqrt(C*C0)). Finite grid and nominal material values limit accuracy.
"""
import argparse
import numpy as np
from scipy.sparse import coo_matrix
from scipy.sparse.linalg import spsolve

def estimate(w,g,h,step):
    t=.070; mask=.010 # selected JLC061621-7628 outer copper; not an impedance guarantee
    # Mesh nodes are potential samples. Edges use permittivity at perpendicular faces.
    x=np.arange(0,1.00+step/2,step);y=np.arange(0,.80+step/2,step)
    X,Y=np.meshgrid(x,y);ny,nx=X.shape
    metal=(X>=g/2-1e-10)&(X<=g/2+w+1e-10)&(Y>=h-step/2)&(Y<=h+t+step/2)
    def er(x,y):
        covered=(y<h+mask)|((x>=g/2-mask)&(x<=g/2+w+mask)&(y<h+t+mask))
        return np.where(y<h,4.2,np.where(covered,3.5,1))
    ids=np.arange(nx*ny).reshape(ny,nx); i=np.r_[ids[:,:-1].ravel(),ids[:-1,:].ravel()];j=np.r_[ids[:,1:].ravel(),ids[1:,:].ravel()]
    ex=er(X[:,:-1]+step/2,Y[:,:-1]);ey=er(X[:-1,:],Y[:-1,:]+step/2)
    free=~metal;free[[0,-1],:]=False;free[:,[0,-1]]=False
    cf=[]
    for eps in (np.ones(i.shape),np.r_[ex.ravel(),ey.ravel()]):
        M=coo_matrix((np.r_[eps,eps,-eps,-eps],(np.r_[i,j,i,j],np.r_[i,j,j,i])),shape=(nx*ny,nx*ny)).tocsr()
        v=metal.ravel().astype(float);u=free.ravel();v[u]=spsolve(M[u][:,u],-(M@v)[u]);cf.append((M@v)[metal.ravel()].sum()*8.8541878128e-12)
    return 2/(299792458*np.sqrt(cf[0]*cf[1]))
if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    for key,default in [('width',.27),('gap',.22),('height',.203),('mesh',.005)]:p.add_argument('--'+key,type=float,default=default)
    a=p.parse_args();print(f'{estimate(a.width,a.gap,a.height,a.mesh):.2f} ohms differential (nominal estimate only)')
