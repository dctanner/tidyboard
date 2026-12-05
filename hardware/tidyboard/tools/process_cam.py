#!/usr/bin/env python3
"""Refine *rather than discard* conservative plot_check.py findings. Units mm.

Match every plotted Excellon hit/slot, measure annular copper after registering
its own nominal net and test holes against foreign copper. Never use source net
names to bridge islands (cam_audit.py must pass independently). Mask web
inspection distinguishes touching pieces of a single physical land from bridges.
"""
import collections,json,math,sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[3]/'manufacturing/argo-process'))
from plot_check import geom,read_x2,lookup,classify
from gerbonara import ExcellonFile
from shapely import STRtree,Point,union_all

def audit(cam,expected):
    holes=[];unused=set(range(len(expected)));etr=STRtree([Point(row['x'],row['y']) for row in expected]);tol=.001
    for kind in ['PTH','NPTH']:
        for o in ExcellonFile.open(lookup(cam,'*-'+kind+'.drl')).objects:
            h=geom(o);p=h.centroid;js=[int(j) for j in etr.query(p,predicate='dwithin',distance=tol) if j in unused];assert len(js)==1,('ambiguous/unregistered hole',p,js);j=js[0];unused.remove(j);r=expected[j];assert (kind=='NPTH')==(r['kind']=='NPTH')
            # Slot geometric end-to-end length may be rotated. Excellon Line
            # objects have an actual centerline rather than an aspect ratio.
            w=o.aperture.diameter;l=w+(math.hypot(o.x2-o.x1,o.y2-o.y1) if hasattr(o,'x2') else 0);assert abs(r['width']-w)<tol and abs(r['length']-l)<tol,(r,w,l);holes.append((h,r))
    assert not unused,('native hole missing from Excellon',unused)
    issues=[];mask=[];rings={};pofv=[];covers=collections.Counter();hs=[h for h,_ in holes];tree=STRtree(hs)
    for i,(h,r) in enumerate(holes):
        for j in tree.query(h,predicate='dwithin',distance=.45):
            if j<=i:continue
            H,s=holes[j];d=h.distance(H);limit=.2 if r['kind']==s['kind']=='via' else .45
            if d<limit-tol:issues.append(dict(kind='hole-wall',a=r['id'],b=s['id'],gap=round(d,6),required=limit))
    for ext in ['gtl','g1','g2','g3','g4','gbl']:
        outer=ext in ['gtl','gbl'];rows=[]
        for o,a in read_x2(lookup(cam,'*.'+ext)):
            n=(a.get('.N') or ('',))[0];pid=a.get('.P',());rows.append((geom(o),'pad' if pid else classify(o),n,','.join(pid)))
        gs=[r[0] for r in rows];tree=STRtree(gs)
        for h,r in holes:
            p=h.centroid; own=r['net'];candidates=tree.query(h,predicate='dwithin',distance=.31);metal=[]
            for j in candidates:
                g,typ,n,label=rows[j];dist=h.distance(g)
                # Unnumbered metal mechanical pegs have no net. Only a single
                # actual flash centered on the drilled barrel may own it.
                mech=not own and r['kind']=='PTH' and typ=='pad' and g.centroid.distance(p)<tol
                if outer and typ=='pad' and label and r['kind']!='NPTH' and n==own and g.intersection(h).area>1e-6 and (r['kind']=='via' or r['id']=='U101.25'):
                    pofv.append(dict(layer=ext,drill=r['id'],kind=r['kind'],xy=[r['x'],r['y']],net=own,land=label))
                if (own and own==n) or mech:
                    if typ in ('pad','via','pour'):metal.append(g)
                    continue
                limit=.20 if r['kind'] in ['via','NPTH'] else (.28 if outer else .30)
                if dist<limit-.0002:issues.append(dict(kind='hole-copper',layer=ext,a=r['id'],hole=r['kind'],own=own,b=label or n,feature=typ,other=n,gap=round(dist,6),required=limit))
            if r['kind']!='NPTH':
                u=union_all(metal);ring=h.distance(u.boundary) if u.covers(h) else 0;limit=.10 if r['kind']=='via' else .15
                if not outer and u.is_empty:continue # omitted unused inner ring (still test foreign Cu)
                if ring<limit-.001:issues.append(dict(kind='annulus',layer=ext,a=r['id'],net=own,mm=round(ring,6),required=limit))
                covers[ext]+=1;kk=ext+':'+r['kind'];rings[kk]=min(rings.get(kk,1e9),round(ring,6))
        if outer:
            ms=read_x2(lookup(cam,'*.'+('gts' if ext=='gtl' else 'gbs')));sh=[geom(o) for o,_ in ms];mt=STRtree(sh)
            for i,g in enumerate(sh):
                owners={rows[j][2] for j in tree.query(g,predicate='intersects') if rows[j][1] in ('via','pad') and rows[j][0].intersection(g).area>1e-6}
                if len(owners)>1:issues.append(dict(kind='mask-multiple-pad-nets',layer=ext,opening=i,nets=sorted(owners)))
                for j in tree.query(g,predicate='dwithin',distance=.0898):
                    metal,kind,n,land=rows[j]
                    if kind=='track' and (not n or n not in owners):issues.append(dict(kind='mask-opening-to-track',layer=ext,opening=i,ref=ms[i][1].get('.C'),nets=sorted(owners),track=n,gap=round(g.distance(metal),6),required=.09))
                for j in mt.query(g,predicate='dwithin',distance=.0998):
                    if j<=i:continue
                    h=sh[j];d=g.distance(h);A=ms[i][1].get('.C');B=ms[j][1].get('.C');one=union_all([g,h]);ps=[rows[t] for t in tree.query(one,predicate='intersects') if rows[t][1]=='pad' and rows[t][0].intersection(one).area>1e-6];nets={row[2] for row in ps};raw=union_all([row[0] for row in ps]);physical=(d==0 and A==B and bool(A) and len(nets)==1 and '' not in nets and 'N/C' not in nets and raw.geom_type=='Polygon' and one.difference(raw.buffer(.0002)).area<1e-7)
                    rec=dict(kind='mask',layer=ext,objects=[i,int(j)],refs=[A,B],nets=sorted(nets),lands=sorted({r[3] for r in ps}),gap=round(d,6),one_physical_land=physical);mask.append(rec)
                    if not physical:issues.append(rec)
    return dict(registered_drills=len(holes),plated_in_land=pofv,registered_metal=covers,min_observed_ring=rings,mask_web_details=mask,issues=issues)

if __name__=='__main__':
    out=audit(Path(sys.argv[1]),json.loads(Path(sys.argv[2]).read_text()));print(json.dumps(out,indent=2));sys.exit(bool(out['issues']))
