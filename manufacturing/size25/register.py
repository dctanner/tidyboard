"""Compare native profile, drill walls/slots, signal strokes, and actual filled-zone area to fresh films.
Supply all six/eight layers. Native y-down -> plot y-up; never align files by translating them.
Gerber is independent of the connectivity labelling in this check. This is NOT SI/thermal qualification.
"""
from pathlib import Path
import json,math,sys,collections
import pcbnew as k
from shapely import Point, LineString, MultiPoint, Polygon, STRtree, union_all, line_interpolate_point, distance
import numpy as np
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
    require(not a,'surplus profile stroke');adj=collections.defaultdict(list);xy_ext=[];arcs=[]
    for i,(o,_) in enumerate(gs):
        A=(o.x1,o.y1);C=(o.x2,o.y2);adj[A].append(i);adj[C].append(i);xy_ext.extend((A,C));integral=(A[0]*C[1]-A[1]*C[0])/2
        if type(o).__name__=='Arc':
            cx,cy=o.center;r=math.dist((cx,cy),A);sgn=-1 if o.clockwise else 1;ang=o.sweep_angle();t0=math.atan2(A[1]-cy,A[0]-cx);integral=(cx*(C[1]-A[1])-cy*(C[0]-A[0])+r*r*sgn*ang)/2
            for t in (0,math.pi/2,math.pi,3*math.pi/2):
                if (sgn*(t-t0))%(2*math.pi)<=ang+1e-10:xy_ext.append((cx+r*math.cos(t),cy+r*math.sin(t)))
        arcs.append((A,C,integral))
    require(all(len(z)==2 for z in adj.values()),'non-simple profile junction');todo=set(range(len(gs)));start=curr=arcs[0][0];area=0.
    while todo:
        i=next((i for i in adj[curr] if i in todo),None);require(i is not None,'disconnected outline');todo.remove(i);a,c,delta=arcs[i];area+=delta if curr==a else -delta;curr=c if curr==a else a
    require(curr==start,'unclosed profile');xs,ys=zip(*xy_ext);bbox=(max(xs)-min(xs))*(max(ys)-min(ys));x,y,X,Y=p.bounds
    return p,outer,dict(bounds_mm=list(p.bounds),bbox_mm2=max(bbox,(X-x)*(Y-y)),dielectric_mm2=p.area,exact_CAM_arc_integral_mm2=abs(area),cam_chordized_area_mm2=outer.area,perimeter_xy_mm=list(p.exterior.coords))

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
    spacing={}
    for i,tracks in enumerate(signals):
        # Arc chords <=0.1 um sag; sample actual centerlines every <=.10mm. Nearest *physical mate*
        # with its own width (not a fixed guessed width). Branches and short ends are sectional screens.
        by=collections.defaultdict(list)
        for net,ls,width in tracks:by[net].append((ls,width))
        for n,rows in by.items():
            if not n.endswith('_P'):continue
            mate=by.get(n[:-1]+'N',[]);tree=STRtree([s for s,w in mate]) if mate else None;metals=refs[i].get('GND');mw=np.array([w for s,w in mate]);near=[]
            for ls,w in rows:
                if ls.length<=0:continue
                key=f'{n}:{cu[i]}:{w:g}';row=spacing.setdefault(key,dict(total_mm=0.,mate_missing_mm=0.,side_ground_close_le_0p13_mm=0.,side_ground_open_ge_0p49_mm=0.,mate_gap_histogram_mm={}));row['total_mm']+=ls.length;count=math.ceil(ls.length/.1);dl=ls.length/count;pp=line_interpolate_point(ls,(np.arange(count)+.5)*dl)
                if metals is not None:
                    sd=distance(pp,metals)-w/2;row['side_ground_close_le_0p13_mm']+=float(np.count_nonzero(sd<=.13))*dl;row['side_ground_open_ge_0p49_mm']+=float(np.count_nonzero(sd>=.49))*dl
                else:row['side_ground_open_ge_0p49_mm']+=ls.length
                if tree is None:row['mate_missing_mm']+=ls.length;continue
                ij,ds=tree.query_nearest(pp,all_matches=False,return_distance=True);gaps=ds-(w+mw[ij[1]])/2
                for s,t in ((.138,.156),(.109,.152),(.120,.215),(.160,.165),(.160,.240),(.142,.152),(.242,.152),(.109,.500)):
                    if abs(s-w)>1e-6:continue
                    name=f'length_within_15um_of_{t:.3f}_mm';row[name]=row.get(name,0.)+float(np.count_nonzero(abs(gaps-t)<=.015))*dl
                # 20um-wide edge-gap bins plus >.5mm/overlap tails.
                bins=np.digitize(gaps,np.arange(0.,.501,.020));h=row['mate_gap_histogram_mm']
                for j,c in zip(*np.unique(bins,return_counts=True)):
                    label='negative' if j==0 else '>=0.50' if j>=26 else f'{(j-1)*.02:.2f}..{j*.02:.2f}';h[label]=h.get(label,0.)+int(c)*dl
    vs=[t for t in b.GetTracks() if isinstance(t,k.PCB_VIA)];gv=[xy(t.GetPosition()) for t in vs if t.GetNetname()=='GND'];require(gv,'no through ground vias');
    for v in vs:
        n=v.GetNetname()
        if n.startswith(('USB','CTX','CRX','HDMI0_','PCIE_')) and n.endswith(('_P','_N')):near_v.append([n,*xy(v.GetPosition()),min(math.dist(xy(v.GetPosition()),g) for g in gv)])
    fs={f.GetReference():f for f in b.GetFootprints()};support={}
    if all(n in fs for n in ('H1','H2','H3','H4','J201','HDMI1','J610','J611','J530')):
        def loc(f):return tuple(v/1e6 for v in f.GetPosition())
        posts={n:loc(fs[n]) for n in ('H1','H2','H3','H4')}; hull=MultiPoint(list(posts.values())).convex_hull
        for n in posts:
            q,=list(fs[n].Pads());require(q.GetAttribute()==k.PAD_ATTRIB_NPTH and tuple(q.GetDrillSize())==(3200000,3200000),'wrong support bore: '+n)
        support=dict(posts_mm=posts,post_hull_mm2=hull.area,connector_centers_outside_hull_mm={n:hull.distance(Point(loc(fs[n]))) for n in ('J201','HDMI1','J610','J611','J530','J401','J800')},note='Distance proxy only; not a stiffness, attachment, enclosure or insertion-force test.')
    hot={}
    for name in ('U500','U510','Q900','U101','Q201','Q202','J201','F201','R201','K301','U905','J530','J611','U530','U12','CN1'):
        if name not in fs:continue
        roi=Point(xy(fs[name].GetPosition())).buffer(5,quad_segs=64);hot[name]={}
        for i,conductors in enumerate(refs):hot[name][cu[i]]={n:round(v,5) for n,g in conductors.items() if (v:=roi.intersection(g).area)>1e-7}
    return dict(board_sha256=sha(board),stack=skin,outline=outline,support=support,drills=drills,film_power_ground_mm2_within_R5mm=hot,layer_report=report,power_and_ground_film_mm2=netarea,pair_width_gap_screen=spacing,adjacent_plane_projection_mm_total_GND_5V=coverage,through_transitions_nearest_ground_via_center_mm=near_v,films_sha256={p.name:sha(p) for p in sorted(cam.iterdir())},size_eligible_8L=outline['bbox_mm2']<=7125 and max(outline['dielectric_mm2'],outline['exact_CAM_arc_integral_mm2'])<=7120.967,notes='No product qualification. Native area is KiCad single explicit outline polygonization as on exact95. Frame registered; centres/midpoints checked. Pair-reference projections ignore finite field width, launch/stub effects and AC coupling.')

if __name__=='__main__':print(json.dumps(reg(*map(Path,sys.argv[1:3])),indent=2,allow_nan=False))
