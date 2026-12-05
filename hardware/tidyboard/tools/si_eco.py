#!/usr/bin/env python3
"""Re-entrant only on a pre-ECO joined board: retire two complete L3 HS branches by net, layer AND source geometry.
Do not move unrelated donor tracks, load/return copper, parts or pads. No project rule modifications.
Uses pcbnew 10 and Shapely 2. Writes a distinct board unless caller explicitly installs it.
"""
import math,sys,uuid,json,hashlib
from pathlib import Path
import numpy as np
import pcbnew as k
from shapely.geometry import LineString
from shapely.ops import unary_union
D=Path(__file__).resolve().parents[1]; V=lambda p:k.VECTOR2I(*(int(round(i*1e6)) for i in p)); K=lambda tag:k.KIID(str(uuid.uuid5(uuid.NAMESPACE_URL,'TidyBoard/si/01/'+tag)))
WIDTH=.138; HALF=.147
A=[(132.87,114.7825),(133.06,114.7825),(133.68,114.16),(133.68,112.64),(139.68,106.64),(140.32,106.64),(142.4,104.72),(144.34,104.72),(146.02,103.04),(146.38,103.04)]
B=[(148.36,103.04),(149.1,103.04),(149.58,102.56),(154.00,102.56),(154.48,102.08),(155.52,101.72),(155.95,101.72)]
F=[(156.275,100.86),(156.275,100.68),(156.88,100.68),(157.90,99.66),(158.12,97.36),(157.46,96.70),(157.003,96.70),(157.003,96.22)]
unit=lambda d:d/np.linalg.norm(d);left=lambda u:np.array([-u[1],u[0]])
def offset(path,off):
    """Tangent line/true circular arc pairs; same centre and angle for the two members."""
    path=np.array(path);ds=[unit(b-a) for a,b in zip(path,path[1:])];ends=[path[0]+off*left(ds[0])];parts=[]
    for i,(a,b) in enumerate(zip(ds,ds[1:]),1):
        angle=math.atan2(a[0]*b[1]-a[1]*b[0],a@b);r=min(.65,.42*min(np.linalg.norm(path[i]-path[i-1]),np.linalg.norm(path[i+1]-path[i]))/math.tan(abs(angle)/2));r=max(r,.185);d=r*math.tan(abs(angle)/2);sign=math.copysign(1.,angle);p=path[i]-a*d+off*left(a);q=path[i]+b*d+off*left(b);ctr=path[i]-a*d+r*sign*left(a);mid=ctr+unit((p+q)/2-ctr)*np.linalg.norm(p-ctr);parts.extend([(ends[-1],p),(p,mid,q)]);ends.append(q)
    return parts+[(ends[-1],path[-1]+off*left(ds[-1]))]

def targeted(t):return t.GetNetname() in {'USB2_P','USB2_N','USB31_D_P','USB31_D_N'} and t.GetLayer()==k.In2_Cu and not isinstance(t,k.PCB_VIA)
def signature(t):return [t.GetClass(),t.GetNetname(),list(t.GetStart()),list(t.GetEnd()),list(t.GetMid()) if isinstance(t,k.PCB_ARC) else None,t.GetWidth()]
def apply(b):
    old=[t for t in b.GetTracks() if targeted(t)];src={t.m_Uuid.AsString():signature(t) for t in old};assert len(old)==87 and hashlib.sha256(json.dumps(src,sort_keys=True).encode()).hexdigest()=='082f72f691c73b2ce095a79fc54ee157b3d7d1b26d3b65f2501ca440aba71958'
    gs={g.GetName():g for g in b.Groups()};cnt={};rows={};
    def rm(t):
        g=t.GetParentGroup();
        if g:g.RemoveItem(t)
        b.Remove(t);t.thisown=False
    for t in old:rm(t)
    def add(t,n,tag):
        t.SetNetCode(b.FindNet(n).GetNetCode());t.SetUuid(K(tag));b.Add(t);gs['SERVICE-OTG' if n.startswith('USB2_') else 'USB31-SS'].AddItem(t)
    def append(n,l,parts,w):
        key=(n,l);j=cnt.get(key,0)
        for part in parts:
            if len(part)==3:t=k.PCB_ARC(b);t.SetMid(V(part[1]))
            else:t=k.PCB_TRACK(b)
            t.SetStart(V(part[0]));t.SetEnd(V(part[-1]));t.SetWidth(k.FromMM(w));t.SetLayer(l);add(t,n,f'{n}/{l}/{j}');j+=1
        cnt[key]=j
    def via(n,q,diam,drill,tag):
        t=k.PCB_VIA(b);t.SetPosition(V(q));t.SetViaType(k.VIATYPE_THROUGH);t.SetWidth(k.FromMM(diam));t.SetDrill(k.FromMM(drill));t.SetFrontTentingMode(k.TENTING_MODE_TENTED);t.SetBackTentingMode(k.TENTING_MODE_TENTED);add(t,n,tag)
    for positive in [True,False]:
        n='USB2_'+('P' if positive else 'N');x=156 if positive else 156.55;transfer=(x,101.29);first=(147.60 if positive else 146.98,103.04);via(n,transfer,.4,.2,n+'-cross');via(n,first,.5,.25,n+'-first');off=-HALF if positive else HALF
        # Same-face continuation off the service launch; no unused barrel or antipad there.
        rm(next(t for t in b.GetTracks() if isinstance(t,k.PCB_VIA) and t.GetNetname()==n and t.GetPosition()==V((132.347,115.207 if positive else 114.358))))
        for pts,l in [(A,k.F_Cu),(B,k.B_Cu),(F,k.F_Cu)]:
            parts=offset(pts,-off if pts is A else off);p,q=parts[0][0],parts[-1][-1]
            if pts is A:
                lead=[(132.347,115.207 if positive else 114.358),p];tail=([q,(146.64,104.249),(147.12,104.249),first] if positive else [q,first])
            elif pts is B:
                lead=([first,p] if positive else [first,(147.43,103.54),(148.05,103.54),p]);tail=[q,transfer] if positive else [q,(156.22,101.867),(156.55,101.537),transfer]
            else:lead=[transfer,p];tail=[q,(156.622,95.386) if positive else (157.384,95.3845)]
            parts=list(zip(lead,lead[1:]))+parts+list(zip(tail,tail[1:]));append(n,l,parts,WIDTH)
            # The field calculation specifies no coplanar pour closer than .50 mm. Apply ONLY fill keepouts, NOT copper/moats on reference planes.
            # Sample circular arcs densely for keepout polygon; the signal copper itself is a native KiCad arc.
            path=[]
            for part in parts:
                if len(part)==2:path+=list(part);continue
                a,m,c=map(np.array,part);ab=m-a;ac=c-a;o=a+np.linalg.solve(np.array([ab,ac]),[ab@ab/2,ac@ac/2]);v=a-o;angle=math.atan2(np.cross(np.r_[v,0],np.r_[c-o,0])[2],v@(c-o));path.extend(o+np.array([[math.cos(h),-math.sin(h)],[math.sin(h),math.cos(h)]])@v for h in np.linspace(0,angle,24))
            rows.setdefault(l,[]).append(LineString(path).buffer(.573,quad_segs=8))
    for l,polys in rows.items():
        for j,hull in enumerate(sorted(getattr(unary_union(polys),'geoms',[unary_union(polys)]),key=lambda p:p.bounds)):
         hull=hull.simplify(.002);assert hull.geom_type=='Polygon' and not hull.interiors
         z=k.ZONE(b);z.SetUuid(K('outer-fill-clearance'+str(l)+'-'+str(j)));z.SetZoneName('Service HS same-face pour setback');z.SetLayer(l);z.SetIsRuleArea(True);z.SetDoNotAllowTracks(False);z.SetDoNotAllowPads(False);z.SetDoNotAllowVias(False);z.SetDoNotAllowFootprints(False);z.SetDoNotAllowZoneFills(True);poly=z.Outline();poly.NewOutline()
         for q in list(hull.exterior.coords)[:-1]:poly.Append(V(q))
         b.Add(z)
    # Type-C duplicate lands: the original F.Cu trunk already reaches A6/A7. No second long fork to B pins.
    neck=next(t for t in b.GetTracks() if t.m_Uuid.AsString()=='becf831e-b066-555d-a000-6cc40cbb285f');assert neck.GetNetname()=='USB31_D_N' and tuple(neck.GetStart())==(169780000,100332000) and tuple(neck.GetEnd())==(171090000,100332000);rm(neck)
    def polyline(n,l,points):append(n,l,list(zip(points,points[1:])),.142)
    polyline('USB31_D_N',k.F_Cu,[(169.78,100.332),(170.02,100.092),(170.27,100.092),(170.51,100.332),(171.09,100.332)])
    for n,pp,bb in [('USB31_D_N',[(171.09,100.332),(171.86,101.28)],[(171.86,101.28),(172.04,101.082),(172.49,101.082)]),('USB31_D_P',[(171.09,101.332),(171.33,101.332)],[(171.33,101.332),(171.45,101.332),(171.45,101.10),(171.968,100.582),(172.128,100.742),(172.24,100.742),(172.49,100.582)])]:
        via(n,pp[-1],.4,.20,'flip-short-'+n);polyline(n,k.F_Cu,pp);polyline(n,k.B_Cu,bb)
    for i,q in enumerate(STITCHES):via('GND',q,.4 if i==3 else .45,.20,'return-'+str(i))
    k.ZONE_FILLER(b).Fill(b.Zones());b.BuildConnectivity()
    for t in b.GetTracks():
        if t.GetNetname()=='GND' and t.m_Uuid.AsString() in {K('return-'+str(i)).AsString() for i in range(len(STITCHES))}:assert all(b.GetConnectivity().IsConnectedOnLayer(t,l) for l in (k.In1_Cu,k.In4_Cu))
STITCHES=[(147.29,102.39),(147.35,104.79),(155.425,102.44),(171.775,100.19),(157.80,94.685)]
if __name__=='__main__':
    a,o=map(Path,sys.argv[1:]);assert a.resolve()!=o.resolve();b=k.LoadBoard(str(a));apply(b);assert k.SaveBoard(str(o),b,True)
