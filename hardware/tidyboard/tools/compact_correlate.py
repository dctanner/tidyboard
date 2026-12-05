"""Lookup tables for compact_search; scores number of occupied half-mm pixels
at a given whole-mm translation. Includes both courtyards and conductor union.
The search cannot substitute for a board-level geometry test."""
import numpy as np,sys
from pathlib import Path
from compact_masks import sources
out=Path(sys.argv[1]);masks=[np.load(out/(m+'.npy')) for m in sources];size=(512,512)
def orient(m,o):
    if o>=4:m=m[[3,2,1,0,5,4],:,::-1] # flip across local vertical axis
    return np.rot90(m,-(o%4),axes=(1,2))
# Direct orientation indexing for C++ speed. Only run inverse FFT at the
# period actually needed by a pair, sample integer offsets, clamp to bounds.
for i,raw in enumerate(masks):
 for j in range(i+1,len(masks)):
    path=out/f'{i}-{j}.bin';f=path.open('wb')
    for a in range(4 if i==0 else 8):
        A=orient(raw,a).astype(float)
        for b in range(8):
            B=orient(masks[j],b).astype(float);hh,ww=[x+y for x,y in zip(A.shape[1:],B.shape[1:])];h,w=[2**int(np.ceil(np.log2(z))) for z in (hh,ww)]
            v=np.fft.irfft2((np.fft.rfft2(A,s=(h,w),axes=(-2,-1))*np.conj(np.fft.rfft2(B,s=(h,w),axes=(-2,-1)))).sum(axis=0),s=(h,w),axes=(-2,-1));
            ymin,xmin=-B.shape[1]//2,-B.shape[2]//2;ymax,xmax=A.shape[1]//2,A.shape[2]//2
            arr=np.rint(v[np.ix_(np.arange(ymin,ymax+1)*2%h,np.arange(xmin,xmax+1)*2%w)]).clip(0,65535).astype('<u2');f.write(arr.tobytes())
    f.close()
