#!/usr/bin/env python3
"""Fail-closed 2-D gross fit screen from *actual* KiCad placements and explicit mating datums.
See PLACEMENT.md. 3-D plugs, chassis, airflow, tolerances and service trials remain gates.
"""
import argparse, json, math
from pathlib import Path
import pcbnew as k
from shapely import Polygon, Point, box

# (native footprint ID, local mouth centre, outward unit vector, shell width)
DATUM={
 'USB4105':('Connector_USB:USB_C_Receptacle_GCT_USB4105-xx-A_16P_TopMnt_Horizontal',(0,3.675),(0,1),8.94),
 'XT60PW-M':('Connector_AMASS:AMASS_XT60PW-M_1x02_P7.20mm_Horizontal',(3.6,-16.35),(0,-1),15.5),
}

def check(path, spec):
    board=k.LoadBoard(str(path.resolve())); pcs={p.GetReference():p for p in board.GetFootprints()}; ports=spec['ports']; problems=[]; results=[]; envelopes=[]
    count=lambda name:sum(p['type']==name for p in ports)
    if count('USB')<2 or count('XT60')!=1 or len({p['ref'] for p in ports})!=len(ports):problems.append('require distinct USB ports (at least two) and exactly one pack XT60')
    poly=k.SHAPE_POLY_SET();ok=board.GetBoardPolygonOutlines(poly,False)
    if not ok or poly.OutlineCount()!=1:return {'problems':['not exactly one explicit native outer outline'], 'ports':[]}
    ring=poly.Outline(0); pcb=Polygon([(ring.CPoint(i).x*1e-6,ring.CPoint(i).y*1e-6) for i in range(ring.PointCount())]);assert pcb.is_valid,'Invalid native perimeter'
    obstacles={}
    for ref,p in pcs.items():
        # Conservative BOTH-side body bounds, excluding value/reference (not Z-aware).
        b=p.GetBoundingBox(False,False);obstacles[ref]=box(b.GetLeft()*1e-6,b.GetTop()*1e-6,b.GetRight()*1e-6,b.GetBottom()*1e-6)
    obstacles.update({f'external:{name}':Polygon(pts) for name,pts in spec.get('obstacle_polygons_mm',{}).items()})
    for port in ports:
        r=port['ref'];p=pcs.get(r);part=port['datum'];kind=port['type'];assert kind in ['USB','XT60']
        if p is None:problems.append(f'missing {r}');continue
        if part in DATUM:fid,center,direction,shell=DATUM[part]
        else:
            custom=spec['reviewed_other_datums'][part];assert custom['drawing_reference'];fid,center,direction,shell=(custom[key] for key in ('footprint_id','local_mouth_mm','local_outward','shell_width_mm'))
        if p.GetFPIDAsString()!=fid or p.GetLayer()!=k.F_Cu:
            problems.append(f'{r}: footprint mismatch or bottom-side placement (requires reviewed transformed datum)');continue
        if (kind=='XT60')!=(part=='XT60PW-M') and part in DATUM:problems.append(r+': role/datum mismatch');continue
        rot=math.radians(-p.GetOrientationDegrees());c=math.cos(rot);s=math.sin(rot);cx,cy=center;dx,dy=direction
        assert abs(math.hypot(dx,dy)-1)<1e-6 and shell>0
        ux,uy=c*dx-s*dy,s*dx+c*dy;mx,my=p.GetX()*1e-6+c*cx-s*cy,p.GetY()*1e-6+s*cx+c*cy
        def pt(ax,lat):return (mx+ax*ux-lat*uy,my+ax*uy+lat*ux)
        width,depth=(16.,35.) if kind=='USB' else (24.,45.)
        width=max(width,float(port.get('plug_width_mm',0)));depth=max(depth,float(port.get('engagement_clear_mm',0)))
        # Require the local front edge across shell width, with material behind and
        # empty space outside; no cheating by pointing at a distant edge or cutout.
        for lat in [-shell*.49,0,shell*.49]:
            if not pcb.covers(Point(pt(-1.,lat))) or pcb.covers(Point(pt(.60,lat))):
                problems.append(f'{r}: mouth not aligned and outward across actual exterior edge');break
        def sweep(w,d):return Polygon([pt(.6,-w/2),pt(d,-w/2),pt(d,w/2),pt(.6,w/2)])
        plug=sweep(width,depth);grip=sweep(width+6,depth);envelopes.append((r,plug,grip))
        if pcb.intersection(plug).area>.001:problems.append(r+': swept plug returns over board')
        for name,g in obstacles.items():
            if name!=r and g.intersection(grip).area>.001:problems.append(f'{r}: approach/grip obstructed by {name}')
        results.append({'ref':r,'mouth_mm':[round(mx,3),round(my,3)],'outward':[round(ux,5),round(uy,5)],'plug_sweep_mm':list(plug.exterior.coords)[:-1]})
    for r,_,grip in envelopes:
        for s,plug,_ in envelopes:
            if r!=s and grip.intersection(plug).area>.001:problems.append(f'{r}: not serviceable while {s} is mated')
    return {'problems':problems,'ports':results,'note':'2-D gross fit only; explicit fabricated Z-stack/panel/plug/cable access & heat trials required'}

if __name__=='__main__':
    a=argparse.ArgumentParser();a.add_argument('pcb',type=Path);a.add_argument('spec',type=Path);q=a.parse_args();r=check(q.pcb,json.loads(q.spec.read_text()));print(json.dumps(r,indent=2));raise SystemExit(int(bool(r['problems'])))
