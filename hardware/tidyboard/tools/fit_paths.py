"""Mounted-side clearance screening. KiCad Python + Shapely; see mechanical/FIT.md.
For nominal CM5 underside solids additionally pass --cm5-bounds scratch.json from
mechanical/cm5_measure.py. A drawing-bound screen, NOT an enclosure or mating trial.
"""
from pathlib import Path
import math,argparse,json,sys
import pcbnew as k
from shapely.geometry import Polygon,box,Point
from shapely import affinity
D=Path(__file__).resolve().parents[1];sys.path.insert(0,str(D/'mechanical'))
from make_envelopes import BODIES,NAMES

def project(f,x,y):
    a=math.radians(f.GetOrientationDegrees());y*=(-1 if f.IsFlipped() else 1)
    return (f.GetX()/1e6+x*math.cos(a)+y*math.sin(a),f.GetY()/1e6-x*math.sin(a)+y*math.cos(a))

def screen(b,cm5=None):
    fs={f.GetReference():f for f in b.GetFootprints()}; g={}; holes={};side=lambda r:fs[r].GetLayer()
    for r,f in fs.items():
        if f.IsDNP() or f.GetFPIDAsString().startswith('TestPoint:TestPoint_Pad_'):continue # exposed copper lands: not a body rising off the PCB; probe access separate
        if r in NAMES:
            x,y,X,Y,z,Z=BODIES[NAMES[r]];g[r]=Polygon([project(f,*q) for q in ((x,y),(X,y),(X,Y),(x,Y))]);continue
        bb=f.GetBoundingBox(False,False);g[r]=box(bb.GetLeft()/1e6,bb.GetTop()/1e6,bb.GetRight()/1e6,bb.GetBottom()/1e6)
    for i,p in enumerate(fs['MODULE1'].Pads()):holes[str(i)]=Point(p.GetPosition().x/1e6,p.GetPosition().y/1e6).buffer(3.25) # M2.5 screw tool fixture allocation
    # mouth in unflipped footprint coordinates. Axial sweeps include full supported cable/plug bodies,
    # not a centerline ray. USB4105 and Xunpu are distinct native receptacles.
    # width x depth incl boot: engineering requirements for supported harness, not universal plug maxima.
    rows={'J530':(0,3.675,1,16,35,6),'J610':(0,5.0815,1,16,35,6),'J611':(0,4.715,1,16,35,6),'J201':(3.6,-16.35,-1,24,45,6),'HDMI1':(0,4.914,1,12,35,6),
          'J101':(0,3.70,1,8.57,39,1),'J104':(0,2.3075,1,11.4,25,2),'J102':(0,2.47,1,7.5,16,2),'J103':(0,2.47,1,7.5,16,2)}
    keyed=fs['J103'].GetFPIDAsString()=='TidyJoined:GH4-SIDE'
    if keyed:rows['J103']=(0,2.55,1,8.5,19,2) # GH side-entry, mating housing width 6.25; supported boot allocation 8.5
    ext={'J530','J610','J611','J201','HDMI1'}; sw={};records={};problems=[];top=k.F_Cu;topology=k.SHAPE_POLY_SET();assert b.GetBoardPolygonOutlines(topology,False) and topology.OutlineCount()==1;ch=topology.Outline(0);pcb=Polygon([(ch.CPoint(i).x/1e6,ch.CPoint(i).y/1e6) for i in range(ch.PointCount())]);assert pcb.is_valid
    for r,(x,y,d,w,dist,margin) in rows.items():
        f=fs[r]
        def envelope(width):return Polygon([project(f,x+xx,y+d*yy) for xx,yy in ((-width/2,.60),(width/2,.60),(width/2,dist),(-width/2,dist))])
        volume=envelope(w);grip=envelope(w+margin);sw[r]=(volume,grip);intruders=[]
        for name,geom in g.items():
            if name==r or name=='MODULE1' or side(name)!=side(r):continue
            if grip.intersection(geom).area>.001:intruders.append(name)
        if f.IsFlipped():intruders+=[f'CM5 screw/tool {n}' for n,geom in holes.items() if grip.intersection(geom).area>.001]
        if r in ext and volume.intersection(pcb).area>.001:intruders+=['PCB exterior']
        records[r]=dict(mouth=project(f,x,y),width=w,axial=dist,grip_total_width=w+margin,polygon=list(grip.exterior.coords)[:-1],intersect=sorted(intruders));problems+=[f'{r}: {n}' for n in intruders]
    for r in ext:
        for s in ext-{r}:
            if sw[r][1].intersection(sw[s][0]).area>.001:problems.append(f'{r} grip intersects {s} plug')
    # SPI is a vertical wire-to-board receptacle: its approach is along +Z, not a horizontal FPC.
    r='J105';access=g[r].buffer(1.0,join_style='mitre');records[r]=dict(axis='+Z',approach_mm=20,intersect=sorted(n for n,o in g.items() if n!=r and side(n)==top and access.intersection(o).area>.001));problems+=[f'{r}: {n}' for n in records[r]['intersect']]
    vertical={}
    for name in ('J202','J203','J401','J800'):
        # Vertical mated plug overlaps a package in XY need not mean contact in Z.
        # Report conservative lower-board projections explicitly rather than pretending
        # the connector mating-plane and wire-exit heights are known.
        zone=g[name].buffer(1.,join_style='mitre');vertical[name]={'axis':'-Z' if fs[name].IsFlipped() else '+Z','straight_stroke_mm':30,'xy_grip_guard_mm':1,'adjacent_bodies_for_z_review':sorted(n for n,o in g.items() if n!=name and side(n)==side(name) and zone.intersection(o).area>.001)}
    stack=4.0 if all(fs[r].GetValue()=='10164227-1004A1RLF' for r in ('CN1','CN2')) else 3.0
    underside={'revision':'CM5R5 only','stack_nominal_mm':stack,'xy_guard_mm':.2,'z_stack_allowance_mm':.2,'cm5_bounds_loaded':cm5 is not None}
    if cm5 is not None:
        # Official STEP module x=0..55 and y=0..40. Register to four 3.5-inset holes. Top
        # of module faces down/out from carrier. With original carrier pose x+, y+ map to PCB x+, y+.
        mod=fs['MODULE1']; origin=project(mod,36.5,3.5);angle=math.radians(mod.GetOrientationDegrees()-90);c=math.cos(angle);s=math.sin(angle)
        def clear(region,h):
            xy=affinity.affine_transform(region,[c,-s,s,c,-c*origin[0]+s*origin[1],-s*origin[0]-c*origin[1]]).buffer(.20,join_style='mitre')
            solids=[o for o in cm5 if xy.intersects(box(o[0],o[1],o[3],o[4]))];lowest=min(o[2] for o in solids);return round(stack+lowest-.20-h,3)
        undir={}
        for r,h in [('J101',2.15),('J104',1.70)]:
            undir[r]=dict(closed_body_margin_mm=clear(g[r],h),approach_margin_mm=clear(sw[r][0],h));
            if min(undir[r].values())<0:problems.append(f'{r} intersects mounted CM5')
        undir['J101']['open_latch_margin_mm']=clear(g['J101'],3.4);underside.update(undir)
        # A conservative 1.00-mm tail+fillet allowance below the carrier for either USB.
        # Only actual through lands within the CM5 projection; check every one separately.
        tails={}
        for r in ('J610','J611'):
            results=[]
            for p in fs[r].Pads():
                if p.GetDrillSize().x<=0 or p.GetAttribute()==k.PAD_ATTRIB_NPTH:continue
                bb=p.GetBoundingBox();gpad=box(bb.GetLeft()/1e6,bb.GetTop()/1e6,bb.GetRight()/1e6,bb.GetBottom()/1e6)
                if gpad.intersects(g['MODULE1']):results.append(clear(gpad,1.00))
            tails[r]={'through_lands_over_cm5':len(results),'min_margin_mm':min(results) if results else None}
            if results and min(results)<0:problems.append(f'{r}: USB tail/fillet conflicts with CM5')
        underside['through_lands_1mm_allowance']=tails # legacy comparative screen, not the comprehensive dimensional result
        if keyed:
            assert len(cm5)==1076
            from keyed_stack import all_intersections
            underside['all_intersections']=all_intersections(b,fs,g,clear,problems,sw)
    return dict(paths=records,vertical_harness_review=vertical,underside=underside,objections=sorted(problems),limitations=['No case, heat sink, unmanaged cable bend, installed screw stack or live bench fit represented.','Pre-latch PCIe flex before seating CM5; reserve straight flex to free bend outside outline.','HDMI supported boot allocation ≤12 mm; larger boots require a larger port pitch. J102/J103 straight harness paths are checks, not permission to bend against a connector.'])

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('board');p.add_argument('--cm5-bounds',type=Path);a=p.parse_args();print(json.dumps(screen(k.LoadBoard(a.board),json.loads(a.cm5_bounds.read_text()) if a.cm5_bounds else None),indent=2))
