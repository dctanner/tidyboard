#!/usr/bin/env python3
"""Hot sheet-resistance screen of U510's pour-only local feed, from *saved fill*.
Crop deliberately discards all outside parallel copper. Square-cell FV model,
not a certified worst-case R: plating, solder, etch, terminal injection and
heat spreading remain conditional. Needs KiCad 10 pcbnew/scipy/shapely 2.
"""
import argparse,hashlib,json,math
from pathlib import Path
import numpy as np,pcbnew as k
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import connected_components
from scipy.sparse.linalg import spsolve
from shapely import Polygon,Point,box,union_all,contains_xy,make_valid
D=Path(__file__).resolve().parents[1]
LAY=[k.F_Cu,k.In1_Cu,k.In2_Cu,k.In3_Cu,k.In4_Cu,k.B_Cu]
# The extra crop also removes unrelated supply loops and avoids plane-edge solving artifacts.
X0,Y0,X1,Y1=125.,154.,140.,172.
BOX=box(X0,Y0,X1,Y1);RHO=.01724*(1+.00393*60) # 80 C; ohm mm²/m

def register(b):
 # Rigid translation of the U510 regulator: preserve the same physical crop
 # relative to its terminal array and reject rotated assemblies needing review.
 global X0,Y0,X1,Y1,BOX
 u=b.FindFootprintByReference('U510');assert u.GetOrientationDegrees()==90 and not u.IsFlipped();p=u.GetPosition();dx=p.x/1e6-128;dy=p.y/1e6-157
 X0,Y0,X1,Y1=125+dx,154+dy,140+dx,172+dy;BOX=box(X0,Y0,X1,Y1)

def geom(poly):
 def ring(q):return [(p.x/1e6,p.y/1e6) for p in q.CPoints()]
 a=[]
 for i in range(poly.OutlineCount()):
    q=poly.COutline(i)
    if q.PointCount()<3:continue
    g=Polygon(ring(q),[ring(poly.CHole(i,j)) for j in range(poly.HoleCount(i))]);g=make_valid(g) if not g.is_valid else g
    if g.intersects(BOX):a.append(g.intersection(BOX))
 return union_all(a)

def run(b,net,source,dest,h):
 register(b)
 def point(p):return np.array([p.x,p.y])/1e6
 conduct=[[] for l in LAY];holes=[];vias=[]
 for z in b.Zones():
    if z.GetNetname()!=net:continue
    for j,l in enumerate(LAY):
        if z.IsOnLayer(l):conduct[j].append(geom(z.GetFilledPolysList(l)))
 for i in [*b.GetTracks(),*(p for f in b.GetFootprints() for p in f.Pads())]:
    bb=i.GetBoundingBox();gb=box(bb.GetLeft()/1e6,bb.GetTop()/1e6,bb.GetRight()/1e6,bb.GetBottom()/1e6)
    if not gb.intersects(BOX):continue
    # Through bores subtracted whether or not on the evaluated net. No plated-pad ideal ties.
    drill=i.GetDrillValue()/1e6 if isinstance(i,k.PCB_VIA) else i.GetDrillSize().x/1e6 if isinstance(i,k.PAD) else 0
    if drill:
        pos=point(i.GetPosition());holes.append(Point(*pos).buffer(drill/2,quad_segs=24))
        if i.GetNetname()==net and isinstance(i,k.PCB_VIA):
            assert i.GetViaType()==k.VIATYPE_THROUGH;vias.append((pos,drill,i.GetWidth(k.F_Cu)/1e6))
    if i.GetNetname()!=net:continue
    for j,l in enumerate(LAY):
        if i.IsOnLayer(l):
            buf=k.SHAPE_POLY_SET();i.TransformShapeToPolygon(buf,l,0,500,k.ERROR_INSIDE);conduct[j].append(geom(buf))
 x=np.arange(X0+h/2,X1,h);y=np.arange(Y0+h/2,Y1,h);X,Y=np.meshgrid(x,y);rows=[];cols=[];Gs=[];grids=[];n=0
 for j,gs in enumerate(conduct):
    g=union_all(gs).difference(union_all(holes)).buffer(-h/math.sqrt(2)-.005);mask=contains_xy(g,X,Y);a=np.full(mask.shape,-1,int);a[mask]=np.arange(n,n+mask.sum());n+=int(mask.sum());grids.append(a)
    # Nominal geometry already inset (full square inside copper + 5um). No unqualified 2 oz assumption.
    G=(.035 if j in (0,5) else .0152)*.8/RHO # Siemens x 1e-3, i.e. 1/mOhm
    for a1,a2 in ((a[:-1,:],a[1:,:]),(a[:,:-1],a[:,1:])):
        ok=(a1>=0)&(a2>=0);rows.extend(a1[ok]);cols.extend(a2[ok]);Gs.extend([G]*int(ok.sum()))
 for pos,drill,dia in vias:
    # One conservative landing cell per layer; no shorting whole barrels to ideal planes.
    near=(X-pos[0])**2+(Y-pos[1])**2;prev=None
    for j,a in enumerate(grids):
        aok=(a>=0)&(near<(dia/2)**2)
        if not aok.any():continue
        i=np.unravel_index(np.argmin(np.where(aok,near,np.inf)),a.shape);idx=a[i]
        if prev is not None:
            # Full-board length per hop, regardless of layer adjacency; 15um hypothetical minimum wall.
            # Adds a full square outer-Cu access term at each hop to avoid ideal point exchange.
            barrel=RHO*1.6/(math.pi*((drill/2+.015)**2-(drill/2)**2));rows.append(prev);cols.append(idx);Gs.append(1/(barrel+RHO/.028))
        prev=idx
 def term(key):
    r,p=key.split('.');fp=b.FindFootprintByReference(r);pad=fp.FindPadByNumber(p);assert pad.GetNetname()==net;xy=point(pad.GetPosition());j=0 if fp.GetLayer()==k.F_Cu else 5;a=grids[j];dist=(X-xy[0])**2+(Y-xy[1])**2;i=np.unravel_index(np.argmin(np.where(a>=0,dist,np.inf)),a.shape);assert math.sqrt(dist[i])<.25,(key,dist[i]);return a[i]
 start,end=term(source),term(dest);r=np.array(rows);c=np.array(cols);gs=np.array(Gs);L=coo_matrix((np.r_[gs,gs,-gs,-gs],(np.r_[r,c,r,c],np.r_[r,c,c,r])),shape=(n,n)).tocsr();_,component=connected_components(L,directed=False);assert component[start]==component[end],(net,h,'open model');idx=np.flatnonzero((component==component[start])&(np.arange(n)!=end));rhs=(idx==start).astype(float);sol=spsolve(L[idx][:,idx].tocsc(),rhs);res=float(sol[idx==start][0]);assert res>0
 return dict(net=net,terminals=[source,dest],h_mm=h,connected_cells=len(idx)+1,R80_mohm=res)
if __name__=='__main__':
 a=argparse.ArgumentParser();a.add_argument('pcb',nargs='?',type=Path,default=D/'tidyboard.kicad_pcb');a.add_argument('--pitch',type=float,nargs='+',default=[.075,.05]);p=a.parse_args();b=k.LoadBoard(str(p.pcb));print(json.dumps(dict(native_sha256=hashlib.sha256(p.pcb.read_bytes()).hexdigest(),copper_thickness_fraction=.8,min_hypothetical_barrel_wall_um=15,Cu_degC=80,results=[run(b,n,s,e,h) for h in p.pitch for n,s,e in [('+PACK_RUN','TP510.1','U510.7'),('GND','TP511.1','U510.9')]]),indent=2))
