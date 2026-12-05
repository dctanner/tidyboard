#!/usr/bin/env python3
"""Local X2/Excellon dimensional screen, NOT an electrical CAM/impedance signoff.
Requires KiCad 10 metric X2, Gerbonara 1.6.3, Shapely 2.2.0. Output in mm.
Only supported geometry accepted. Reads original Gerber X2 object attributes for
regions (Gerbonara 1.6.3 loses them). Region polygons can contain cut-in holes.
"""
import argparse, collections, json, math, re
from pathlib import Path
from gerbonara import GerberFile, ExcellonFile
from gerbonara.utils import MM, approximate_arc
from shapely import Polygon, LineString, Point, STRtree, union_all, shortest_line
from shapely.ops import polygonize

C=collections.Counter

def geom(o):
    polys=[]
    for p in o.to_primitives(MM):
        if not p.polarity_dark: raise ValueError('Clear primitive: use sequential polarity-aware CAM')
        if type(p).__name__=='Circle': g=Point(p.x,p.y).buffer(p.r,quad_segs=64)
        elif type(p).__name__=='Line': g=LineString([(p.x1,p.y1),(p.x2,p.y2)]).buffer(p.width/2,quad_segs=64)
        elif type(p).__name__=='Arc':
            pts=list(approximate_arc(p.cx,p.cy,p.x1,p.y1,p.x2,p.y2,p.clockwise,.0001))
            g=LineString(pts).buffer(p.width/2,quad_segs=64)
        elif type(p).__name__=='Rectangle':
            # Gerbonara 1.6.3 Rectangle.to_arc_poly gives an axis-aligned bounding
            # box at non-zero rotation; use actual rotated rectangle corners.
            c,s=math.cos(p.rotation),math.sin(p.rotation)
            g=Polygon([(p.x+c*x-s*y,p.y+s*x+c*y) for x,y in [(-p.w/2,-p.h/2),(p.w/2,-p.h/2),(p.w/2,p.h/2),(-p.w/2,p.h/2)]])
        else:
            ap=p.to_arc_poly(); outline=ap.approximate_arcs(.0001).outline if any(ap.arc_centers) else ap.outline
            g=Polygon(outline).buffer(0)
        polys.append(g)
    return union_all(polys)

def read_x2(f):
    text=f.read_text(); active={}; regions=[]
    if '%MOMM*%' not in text or '%LPC*%' in text: raise ValueError('Unsupported units/polarity')
    for line in text.splitlines():
        if m:=re.fullmatch(r'%TO(\.\w+)(?:,(.*))?\*%',line):active[m[1]]=tuple((m[2] or '').split(','))
        elif line=='%TD*%': active.clear()
        elif m:=re.fullmatch(r'%TD(\.\w+)\*%',line):active.pop(m[1],None)
        elif line=='G36*':regions.append(active.copy())
    objs=GerberFile.open(f).objects
    assert len(regions)==sum(type(o).__name__=='Region' for o in objs)
    reg=iter(regions)
    return [(o,next(reg) if type(o).__name__=='Region' else o.attrs) for o in objs]

def lookup(cam,pattern):
    files=list(cam.glob(pattern)); assert len(files)==1,(pattern,files);return files[0]

def profile(cam):
    paths=[]; regions=[]
    for o,_ in read_x2(lookup(cam,'*.gm1')):
        if type(o).__name__=='Region': regions.append(geom(o)); continue
        lines=o.approximate(max_error=.0001,unit=MM) if type(o).__name__=='Arc' else [o]
        for l in lines:paths.append(LineString([(l.x1,l.y1),(l.x2,l.y2)]))
    rings=list(polygonize(paths))+regions
    solids=[Polygon(r.exterior) for r in rings if r.geom_type=='Polygon']
    if len(solids)!=len(rings) or not solids:raise ValueError('Unsupported or open profile')
    outer=max(solids,key=lambda p:p.area); outline=union_all(paths+[r.boundary for r in regions]);return outer,outline,solids

def classify(o):
    mode=dict(getattr(getattr(o,'aperture',None),'attrs',()) or ()).get('.AperFunction',('pour',))[0]
    return {'ViaPad':'via','ComponentPad':'pad','SMDPad':'pad','ConnectorPad':'pad','Conductor':'track'}.get(mode,'pour')

def example(rows,key,dist,g1,g2,label):
    if key not in rows or dist<rows[key]['mm']:
        line=shortest_line(g1,g2); pos=list(line.coords)[0] if not line.is_empty else list(g1.representative_point().coords)[0]
        rows[key]={'mm':round(dist,6),'xy_plot_mm':[round(x,4) for x in pos],'objects':label}

def run(cam,src):
    outer,outline,solids=profile(cam); blocks=[];layers={}; layernames=('gtl','g1','g2','g3','g4','gbl'); drill={}; holes=[]
    for t in ('PTH','NPTH'):
        objs=ExcellonFile.open(lookup(cam,'*-'+t+'.drl')).objects; sizes=C();
        for o in objs:
            g=geom(o); size=o.aperture.diameter; sizes[f'{type(o).__name__}:{size:.4f}']+=1; holes.append((t,g))
        drill[t]=sizes
    if not all(outer.covers(p) for p in solids): blocks+=['no single outer perimeter enclosing all profile features']
    if not all(outer.covers(g) for _,g in holes): blocks+=['drill artwork outside candidate outer profile']
    job=json.loads(lookup(cam,'*.gbrjob').read_text()); stack=job.get('MaterialStackup',[])
    cu=[s.get('Thickness') for s in stack if s['Type']=='Copper']; diel=[s.get('Thickness') for s in stack if s['Type']=='Dielectric']
    # KiCad serializes gbrjob dielectric values rounded to three decimal places.
    if len(cu)!=6 or len(diel)!=5 or any(abs(x-y)>.0006 for x,y in zip(cu+diel,[.035,.0152,.0152,.0152,.0152,.035,.0994,.55,.1088,.55,.0994])):blocks+=['plotted .gbrjob does not declare JLC06161H-3313 cross-section']
    # Clip centerlines (arcs chordized at 1 um) against named plane copper. Distinguishes
    # 'no L4 plane' from '+5 V plane at 0.1088 mm': neither proves AC continuity.
    planes={}
    for ext,net in [('g1','GND'),('g3','+5V'),('g4','GND')]:
        objs=read_x2(lookup(cam,'*.'+ext)); planes[ext]=union_all([geom(o) for o,a in objs if a.get('.N')==(net,)])
    for k,ext in enumerate(layernames):
        print('screen',ext,file=__import__('sys').stderr,flush=True)
        objs=read_x2(lookup(cam,'*.'+ext)); rows=[]; widths=C(); gaps={}; counts=C(); dp={}; via_at={}
        for o,a in objs:
            kind=classify(o); g=geom(o); nv=a.get('.N',()); n=(nv[0] if nv else '') or '?'; pad=','.join(a.get('.P',()));label=f'{kind}:{n}'+(':'+pad if pad else '')
            rows.append((g,kind,n,label,o))
            if kind=='via':via_at[(round(o.x,4),round(o.y,4))]=n
            if kind=='track' and type(o).__name__ in ('Line','Arc'):widths[f'{o.aperture.diameter:.4f}']+=1
        gs=[r[0] for r in rows]; tree=STRtree(gs)
        if not all(outer.covers(g) for g in gs):blocks.append(ext+' copper outside outer profile')
        for i,(g,kind,n,name,o) in enumerate(rows):
            d=g.distance(outline)
            if d<.2-.0002:counts['edge<0.2']+=1
            example(gaps,'edge',d,g,outline,[name,'profile'])
            # Broad-phase distance query, then exact polygon distance within 0.30 mm.
            for j in tree.query(g,predicate='dwithin',distance=.30):
                if j<=i:continue
                h,k2,n2,name2,o2=rows[j]; unknown= n in ('?','N/C') or n2 in ('?','N/C')
                if n==n2 and not unknown:continue
                types=':'.join(sorted((kind,k2))); key=('unassigned ' if unknown else '')+types
                d=g.distance(h);example(gaps,key,d,g,h,[name,name2]);limit=.15 if types=='pad:pad' else (.10 if types=='pad:track' else .09)
                if d<limit-.0002:counts[key+f'<{limit}']+=1
                if kind==k2=='track' and type(o).__name__==type(o2).__name__=='Line' and n[-2:] in ('_N','_P') and n[:-1]==n2[:-1] and n[-1]!=n2[-1]:
                    vx,vy=o.x2-o.x1,o.y2-o.y1;wx,wy=o2.x2-o2.x1,o2.y2-o2.y1;l=math.hypot(vx,vy);w=math.hypot(wx,wy)
                    if l*w==0 or abs(vx*wy-vy*wx)>.001*l*w:continue
                    a=((o2.x1-o.x1)*vx+(o2.y1-o.y1)*vy)/l;b=((o2.x2-o.x1)*vx+(o2.y2-o.y1)*vy)/l
                    if min(l,max(a,b))-max(0,min(a,b))<.3:continue
                    dp.setdefault(n[:-2],C())[f'{d:.3f}']+=1
        for t,h in holes:
            p=h.centroid
            # Excellon coordinates can be rounded to .001 mm (Gerber: .000001).
            centers=[n for (x,y),n in via_at.items() if math.hypot(x-p.x,y-p.y)<.001]; via=t=='PTH' and len(centers)==1
            own=centers[0] if via else None
            if own is None:
                # Identify PTH by a flash at the hole centre, NOT by any intersecting copper.
                padnets={rows[j][2] for j in tree.query(p,predicate='intersects') if rows[j][1]=='pad' and rows[j][0].centroid.distance(p)<.001}; own=next(iter(padnets)) if len(padnets)==1 else None
            for j in tree.query(h,predicate='dwithin',distance=.31):
                g,kind,n,label,_=rows[j];
                if n==own and own not in ('?','N/C'):continue
                if t=='PTH' and (kind=='pad' or kind=='via') and g.centroid.distance(p)<.001:continue
                key=('via hole' if via else t)+' to '+kind;dist=h.distance(g);example(gaps,key,dist,h,g,[f'{t}:{own}',label]);limit=.2 if via or t=='NPTH' else (.3 if ext in layernames[1:5] else .28)
                if dist<limit-.0002:counts[key+f'<{limit}']+=1
        rings={};hole_gap={}; via_tools=C(); via_open_land=C(); hole_info=[]; tree_h=STRtree([g for _,g in holes]);registered=0
        for i,(t,h) in enumerate(holes):
            p=h.centroid; jlist=[j for j in tree.query(p,predicate='intersects') if rows[j][1] in ('pad','via') and rows[j][0].centroid.distance(p)<.001]; pads=[rows[j] for j in jlist]; isvia=any(r[1]=='via' for r in pads);hole_info.append('via' if isvia else t)
            if t!='PTH': continue
            if not pads: continue   # some projects omit unused annuli on inner layers
            registered+=1; copper=union_all([r[0] for r in pads]);ring=h.distance(copper.boundary) if copper.covers(h) else 0.0
            key='via' if isvia else 'PTH';example(rings,key,ring,h,copper.boundary,[r[3] for r in pads]); lim=.05 if isvia else .15
            if ring<lim-.001:counts[key+' ring below '+str(lim)]+=1
            if isvia:
                via_flash=next(r[0] for r in pads if r[1]=='via'); via_tools[f'{via_flash.bounds[2]-via_flash.bounds[0]:.4f}/{h.bounds[2]-h.bounds[0]:.4f}']+=1
                for j in tree.query(h,predicate='intersects'):
                    pad,k2,_,label,obj=rows[j]; attrs=dict(getattr(getattr(obj,'aperture',None),'attrs',()) or ())
                    if k2=='pad' and attrs.get('.AperFunction',('',))[0]=='SMDPad' and pad.intersection(h).area>1e-7:via_open_land[label]+=1
        if k==0 and dict(via_tools)!=src['via_pad_drill_mm']:blocks.append('native vs registered plotted via pad/drill population differs')
        if k in (0,5) and registered!=sum(t=='PTH' for t,_ in holes):blocks.append(ext+' plated hole without concentric land: inspect registration')
        for i,(t,h) in enumerate(holes):
            for j in tree_h.query(h,predicate='dwithin',distance=.5):
                if j<=i:continue
                h2=holes[j][1];key=':'.join(sorted((hole_info[i],hole_info[j]))); dist=h.distance(h2);lim=.2 if key=='via:via' else .45
                example(hole_gap,key,dist,h,h2,[i,int(j)])
                if dist<lim-.001:counts[key+' hole-hole <'+str(lim)]+=1
        coverage={};refs={'gtl':['g1'],'g2':['g1','g3','g4'],'gbl':['g4']}.get(ext,[])
        for _,kind,n,_,obj in rows:
            if kind!='track' or not n.endswith(('_P','_N')) or not refs:continue
            lines=obj.approximate(max_error=.001,unit=MM) if type(obj).__name__=='Arc' else [obj]; entry=coverage.setdefault(n,collections.defaultdict(float))
            for line in lines:
                ls=LineString([(line.x1,line.y1),(line.x2,line.y2)]);entry['length']+=ls.length
                for ref in refs:entry[ref]+=ls.intersection(planes[ref]).length
        cov={n:{r:round(100*v/m['length'],1) for r,v in m.items() if r!='length'} for n,m in coverage.items()}
        mask=None
        if ext in ('gtl','gbl'):
            shapes=[geom(o) for o,_ in read_x2(lookup(cam,'*.'+('gts' if ext=='gtl' else 'gbs')))];tree_m=STRtree(shapes);mw={};mc=C()
            for i,g in enumerate(shapes):
                for j in tree_m.query(g,predicate='dwithin',distance=.3):
                    if j<=i:continue
                    h=shapes[j];d=g.distance(h);example(mw,'web',d,g,h,[int(i),int(j)])
                    if d<.10-.0002:mc['opening pairs <0.10 including merged']+=1
            mask=dict(minima=mw,counts=mc)
            if mc:blocks.append(ext+' mask web candidates')
        native=src['width_population'][k];match=native==widths
        if not match:blocks.append(ext+' source/plot width histogram differs (inspect graphics)')
        if counts:blocks.append(ext+' sub-limit feature pairs or edge/hole candidates')
        if any(float(w)<.09 for w in widths):blocks.append(ext+' trace below .09')
        layers[ext]=dict(width_population=widths,native_width_population_equal=match,minima_within_search=gaps,below_floor_pairs=counts,parallel_pair_edge_gaps_mm=dp,mask_openings=mask,via_drill_intersects_smd_land=via_open_land,projected_centerline_over_named_plane_percent=cov,registered_via_pad_drill=via_tools,min_ring=rings,hole_to_hole=hole_gap)
    return dict(blocks=blocks,job_size_not_necessarily_outline=job['GeneralSpecs']['Size'],profile_shape_count=len(solids),largest_profile_shape_area_mm2=round(outer.area,4),job_cu_mm=cu,job_dielectric_mm=diel,drill_tool_hit_counts=drill,layers=layers)

if __name__=='__main__':
    ap=argparse.ArgumentParser();ap.add_argument('cam',type=Path);ap.add_argument('source_json',type=Path);a=ap.parse_args();print(json.dumps(run(a.cam,json.loads(a.source_json.read_text())),indent=2,sort_keys=True))
