"""Compare native profile, drill walls/slots, signal strokes, and actual filled-zone area to fresh films.
Supply all six/eight layers. Native y-down -> plot y-up; never align files by translating them.
Gerber is independent of the connectivity labelling in this check. This is NOT SI/thermal qualification.
"""
from pathlib import Path
import json,math,sys,collections
import pcbnew as k
from shapely import Point, LineString, Polygon, union_all
from gerbonara import ExcellonFile
ROOT=Path(__file__).resolve().parents[2];sys.path[:0]=[str(ROOT/'hardware/tidyboard/tools'),str(ROOT/'manufacturing/argo-process'),str(ROOT/'manufacturing/minsize/selected')]
from fabstack import native,files,one,require,sha
from plot_check import read_x2,classify,geom,profile,MM
from minimize import boardpoly

def xy(p):return p.x/1e6,-p.y/1e6
def vec(p):return tuple(round(v,5) for v in p)
def ends(a,b):return tuple(sorted(map(vec,(a,b))))
def mid(o):
    (cx,cy)=o.center; t=math.atan2(o.y1-cy,o.x1-cx)+(-1 if o.clockwise else 1)*o.sweep_angle()/2;r=math.hypot(o.x1-cx,o.y1-cy);return (cx+r*math.cos(t),cy+r*math.sin(t))

def profile_check(b,cam):
    gs=read_x2(one(cam,'*.gm1'));a=collections.defaultdict(list);p=boardpoly(b);outer,line,solids=profile(cam);require(len(solids)==1 and abs(line.length-outer.length)<.001,'open/extra CAM profile strokes')
    for o,_ in gs:
        typ=type(o).__name__;require(typ in ('Arc','Line'),'unsupported Gerber profile');a[(typ,ends((o.x1,o.y1),(o.x2,o.y2)))].append(mid(o) if typ=='Arc' else None)
    for e in [*b.GetDrawings(),*(g for f in b.GetFootprints() for g in f.GraphicalItems())]:
        if e.GetLayer()!=k.Edge_Cuts:continue
        require(e.GetShape() in (k.SHAPE_T_SEGMENT,k.SHAPE_T_ARC),'explicit native line/arc perimeter required');typ='Arc' if e.GetShape()==k.SHAPE_T_ARC else 'Line';key=(typ,ends(xy(e.GetStart()),xy(e.GetEnd())));require(len(a[key])==1,('native/profile mismatch',key));m=a.pop(key)[0]
        if typ=='Arc':require(math.dist(m,xy(e.GetArcMid()))<.001,('profile sweep differs',key,m))
    require(not a,'surplus profile stroke');x,y,X,Y=p.bounds;return p,outer,dict(bounds_mm=list(p.bounds),bbox_mm2=(X-x)*(Y-y),dielectric_mm2=p.area,cam_chordized_area_mm2=outer.area)

def drill_check(b,cam,n,outer):
    # Check matching width and BOTH slot endpoints including rotation, independently of PTH registration by net.
    want=collections.defaultdict(list)
    def idx(kind,pos):return kind,round(pos[0]),round(pos[1])
    def add(kind,a,c,w):
        pos=tuple((x+y)/2 for x,y in zip(a,c));want[idx(kind,pos)].append((a,c,w))
    for t in b.GetTracks():
        if isinstance(t,k.PCB_VIA):
            require(t.GetViaType()==k.VIATYPE_THROUGH and (t.TopLayer(),t.BottomLayer())==(k.F_Cu,k.B_Cu),'non-through via');p=xy(t.GetPosition());add('PTH',p,p,t.GetDrillValue()/1e6)
    for p in b.GetPads():
        if not p.GetDrillSize().x:continue
        s=p.GetEffectiveHoleShape();add('NPTH' if p.GetAttribute()==k.PAD_ATTRIB_NPTH else 'PTH',xy(s.GetStart()),xy(s.GetEnd()),s.GetWidth()/1e6)
    counts={}
    for kind in ('PTH','NPTH'):
        obs=ExcellonFile.open(one(cam,'*-'+kind+'.drl')).objects;counts[kind]=len(obs)
        for o in obs:
            typ=type(o).__name__;require(typ in ('Flash','Line'),'unsupported Excellon toolpath');a,c=((o.x,o.y),(o.x,o.y)) if typ=='Flash' else ((o.x1,o.y1),(o.x2,o.y2));w=o.aperture.diameter;require(outer.covers(geom(o)),'hole/slot outside actual CAM profile');_,i,j=idx(kind,[(v+h)/2 for v,h in zip(a,c)]);ok=[]
            for xi in (i-1,i,i+1):
                for yj in (j-1,j,j+1):
                    key=(kind,xi,yj)
                    for s,e,bore in want.get(key,[]):
                        if abs(w-bore)<.00051 and min(max(math.dist(a,s),math.dist(c,e)),max(math.dist(c,s),math.dist(a,e)))<.0008:ok.append((key,(s,e,bore)))
            require(len(ok)==1,('unregistered Excellon '+kind,a,c,w,ok));key,entry=ok[0];want[key].remove(entry)
    require(not any(want.values()),'missing native drill hits/slots');return counts

def match_tracks(want,observed,ext):
    # KiCad snaps reconstructed plot arc endpoints when converting centre/radius to integer Gerber units.
    # Cancel exact matches, then one-to-one match the residual primitives locally, never by count alone.
    for (net,w,pts,arc),count in (observed-want).items():
        for _ in range(count):
            hits=[key for key,v in want.items() if v>observed[key] and key[:2]==(net,w) and key[3]==arc and max(math.dist(a,b) for a,b in zip(pts,key[2]))<.001]
            require(len(hits)==1,('native/X2 trace registration',ext,net,pts,hits));want[hits[0]]-=1;want[net,w,pts,arc]+=1
    require(want==observed,('missing native track',ext,list((want-observed).items())[:2]))

def reg(board,cam):
    skin=native(board);cu=files(cam,len(skin['layers']));b=k.LoadBoard(str(board));ids=list(b.GetEnabledLayers().CuStack());p,outer,outline=profile_check(b,cam);drills=drill_check(b,cam,len(ids),outer);report={};refs=[];signals=[];netarea={}
    for l,ext in zip(ids,cu):
        want=collections.Counter();zones=collections.Counter();observed=collections.Counter();zs=collections.Counter();conductors=collections.defaultdict(list);traces=[];routes=collections.Counter();refsheets=collections.defaultdict(list)
        for t in b.GetTracks():
            if isinstance(t,k.PCB_VIA) or t.GetLayer()!=l:continue
            want[(t.GetNetname(),t.GetWidth()/1e6,ends(xy(t.GetStart()),xy(t.GetEnd())),isinstance(t,k.PCB_ARC))]+=1
        for z in b.Zones():
            if not z.IsOnLayer(l) or not z.HasFilledPolysForLayer(l):continue
            zones[z.GetNetname()]+=z.GetFilledPolysList(l).Area()/1e12
        for o,a in read_x2(one(cam,'*.'+ext)):
            typ=type(o).__name__;kind=classify(o);g=geom(o);net=(a.get('.N') or ('',))[0].replace('\\002C',',');require(outer.buffer(.0002).covers(g),('copper outside profile',ext,net,g.bounds))
            if typ in ('Line','Arc') and kind=='track':
                observed[(net,o.aperture.diameter,ends((o.x1,o.y1),(o.x2,o.y2)),typ=='Arc')]+=1
                ll=o.approximate(max_error=.0001,unit=MM) if typ=='Arc' else [o];ls=LineString([(ll[0].x1,ll[0].y1)]+[(q.x2,q.y2) for q in ll]);routes[net]+=ls.length
                if net.startswith(('USB','CTX','CRX','HDMI0_','PCIE_')) and net.endswith(('_P','_N')):traces.append((net,ls,o.aperture.diameter))
            if typ=='Region' and kind=='pour':zs[net]+=g.area
            if net in ('GND','+5V','+PACK_RUN','+PACK_PROTECTED','+12V_SERVO','SERVO_12V_SW','H1_VBUS','P0_VBUS','BUCK_VIN'):conductors[net].append(g)
        match_tracks(want,observed,ext)
        # Ignore empty Zone declarations; check copper, not zone outlines. Gerber zone region areas
        # include some separate pad primitives classified as regions on outside layers.
        for net,area in zones.items():require(abs(zs[net]-area)<max(.1,.0003*area),('native/film fill area mismatch',ext,net,area,zs[net]))
        require(sum(routes.values())>=1 or sum(zs.values())>=5,('blank, flash-only or token layer',ext));refs.append({n:union_all(gs) for n,gs in conductors.items()});signals.append(traces)
        report[ext]=dict(native_registered_tracks=sum(observed.values()),routed_mm_by_net=dict(routes),filled_area_mm2_by_net=dict(zs));netarea[ext]={n:round(g.area,4) for n,g in refs[-1].items()}
    # Per-layer actual immediate-neighbour GND coverage. Never look through an intervening copper layer.
    coverage={};near_v=[]
    for i,tracks in enumerate(signals):
        for net,ls,width in tracks:
            for j in [u for u in (i-1,i+1) if 0<=u<len(refs)]:
                key=f'{net}:{cu[i]}:{cu[j]}:{width:g}';row=coverage.setdefault(key,[0.,0.,0.]);row[0]+=ls.length
                for col,n in enumerate(('GND','+5V'),1):
                    if n in refs[j]:row[col]+=ls.intersection(refs[j][n]).length
    vs=[t for t in b.GetTracks() if isinstance(t,k.PCB_VIA)];gv=[xy(t.GetPosition()) for t in vs if t.GetNetname()=='GND'];require(gv,'no through ground vias');
    for v in vs:
        n=v.GetNetname()
        if n.startswith(('USB','CTX','CRX','HDMI0_','PCIE_')) and n.endswith(('_P','_N')):near_v.append([n,*xy(v.GetPosition()),min(math.dist(xy(v.GetPosition()),g) for g in gv)])
    return dict(board_sha256=sha(board),stack=skin,outline=outline,drills=drills,layer_report=report,power_and_ground_film_mm2=netarea,adjacent_plane_projection_mm_total_GND_5V=coverage,through_transitions_nearest_ground_via_center_mm=near_v,films_sha256={p.name:sha(p) for p in sorted(cam.iterdir())},size_eligible_8L=outline['bbox_mm2']<=7125 and outline['dielectric_mm2']<=7120.967,notes='No product qualification. Native area is KiCad single explicit outline polygonization as on exact95. Frame registered; centres/midpoints checked. Pair-reference projections ignore finite field width, launch/stub effects and AC coupling.')

if __name__=='__main__':print(json.dumps(reg(*map(Path,sys.argv[1:3])),indent=2,allow_nan=False))
