#!/usr/bin/env python3
"""Same rated-envelope/area method on both sides of a K301-only edit. Includes retained ballast/TVS.
Default: drawing-bounded hypothetical projection on *unmodified* control copper. --board CANDIDATE
measures native candidate and rejects unregistered movement elsewhere. Not a DRC or a routing offer.
"""
import argparse, hashlib, importlib.util, json, math
from pathlib import Path
import pcbnew as k
from shapely import Polygon, box, union_all
from shapely.prepared import prep
from net_gate import BOARD, OLD_SHA, ROOT, git_blob, must, physical, sha

spec=importlib.util.spec_from_file_location('area',ROOT/'review/space-budget/area.py');m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m)

def largest_rect(geo,step=.25):
    # Largest fully-covered rectangle on this fixed-resolution grid; all cell interiors must fit,
    # not just the centre. The witness is a lower bound, not a maximal arbitrary-angle rectangle.
    if geo.is_empty:return {'area':0,'bounds':None}
    lo,ly,hi,hy=geo.bounds;xx=math.ceil(lo/step);yy=math.ceil(ly/step);n=math.floor(hi/step)-xx;h=[0]*n;g=prep(geo);best=(0,None)
    for j in range(yy,math.floor(hy/step)):
        for i in range(n):
            x=(xx+i)*step;y=j*step;h[i]=h[i]+1 if g.covers(box(x,y,x+step,y+step)) else 0
        st=[]
        for i,v in enumerate(h+[0]):
            a=i
            while st and st[-1][1]>v:
                a,z=st.pop();area=(i-a)*z*step**2
                if area>best[0]:best=(area,[(xx+a)*step,(j+1-z)*step,(xx+i)*step,(j+1)*step])
            if not st or v>st[-1][1]:st.append((a,v))
    return {'area':round(best[0],4),'bounds':best[1]}

def poly(item,layer):
    p=k.SHAPE_POLY_SET();item.TransformShapeToPolygon(p,layer,0,1000,k.ERROR_OUTSIDE);return m.shape(p)
def bbox(item):
    r=item.GetBoundingBox();return box(r.GetLeft()/1e6,r.GetTop()/1e6,r.GetRight()/1e6,r.GetBottom()/1e6)
def polygons(rows):return union_all([Polygon(p[0],p[1:]) for p in rows]);
def measurement(board=None,ids='12345',control=BOARD):
    data=json.loads(git_blob('review/space-budget/current/map.json'));base=data['parts'];parts={r:polygons(d['rings']) for r,d in base.items()};must(data['summary']['board_sha256']==OLD_SHA,'wrong control register');orig=union_all([parts[r] for r in ('K301','D301','R301')]);baseline_outline=polygons(data['outline']);b=k.LoadBoard(str(board or control));fps={f.GetReference():f for f in b.GetFootprints()};outline=m.outline(b);same=outline.symmetric_difference(baseline_outline).area; must(same<.03,'outline changed; requires independent complete fit review')
    # Baseline kicad X,Y poses exactly known; a frozen body box cannot follow a moved survivor.
    old_pose_rows=git_blob('review/harness-fuse/proof/per-ref.csv').decode();import csv,io
    for p in csv.DictReader(io.StringIO(old_pose_rows)):
        ref=p['ref'];f=fps[ref];must(abs(f.GetPosition().x/1e6-float(p['x_mm']))<.002 and abs(f.GetPosition().y/1e6-float(p['y_mm']))<.002 if ref not in ('K301','R301','D301') else True,'moved survivor: '+ref)
        if ref not in ('K301','R301','D301'):
            must((f.IsFlipped() and p['side']=='bottom') or (not f.IsFlipped() and p['side']=='top'),'flipped survivor '+ref)
            must(abs((f.GetOrientationDegrees()-float(p['angle_deg'])+180)%360-180)<.002,'rotated survivor '+ref)
    must(len(fps)==274 and not any(fps[r].IsFlipped() for r in ('K301','D301','R301')),'population or face changed')
    if board:
        must(sha(board)!=OLD_SHA,'candidate is unchanged control');f=fps['K301'];cy=m.shape(f.GetCourtyard(k.F_CrtYd));must(cy.area>=12.2*13.2 and ('1393280-6' in f.GetValue()+f.GetFPIDAsString() or 'V23086' in f.GetValue()+f.GetFPIDAsString()),'unrecognized or under-bounded candidate')
        # Register TE p3 body to drawing datums B/C using its actual lands. Verify the mirror,
        # not just plausible-looking pad separation. Conservative maximum drawing dimensions.
        pads={p.GetNumber():complex(p.GetPosition().x/1e6,p.GetPosition().y/1e6) for p in f.Pads()}; must(len(pads)==len(set(ids))==5,'wrong identity count')
        pos={str(i):pads[p] for i,p in enumerate(ids,1)};physical(pos);rotation=(pos['1']-pos['2'])/(-7.5-6.6j);rotation/=abs(rotation)
        center=complex(-(-1.72+6.),-11.58+6.45);p2=pos['2'];corners=[p2+rotation*(center+complex(i*6.1,j*6.6)) for i,j in [(-1,-1),(1,-1),(1,1),(-1,1)]]
        bb=Polygon([(z.real,z.imag) for z in corners]).envelope;relay=cy.union(bb).intersection(outline)
        # Support passives moved? Enforce same native component/same site shape on new pose, not old XY.
        sup=[]
        for r in ('D301','R301'):
            cr=m.shape(fps[r].GetCourtyard(k.F_CrtYd));must(abs(cr.area-parts[r].area)<.1,'unsupported body/courtyard '+r);sup.append(cr)
        after=union_all([relay,*sup]);mode='native candidate; conservative max-body+native courtyard'
    else:
        must(sha(control)==OLD_SHA,'control projection requires exact control board; supply --board CANDIDATE instead');x,y=159.,167.5
        relay=box(x-6.35,y-6.85,x+6.35,y+6.85);after=union_all([relay,parts['D301'],parts['R301']]);mode='physical projection only, not a routed board; unchanged control copper AND old pads retained in pocket test'
    diff=orig.difference(after);extra=after.difference(orig);others=union_all([s for r,s in parts.items() if base[r]['side']=='top' and r not in ('K301','D301','R301')]);free=diff.difference(others);clip=free.envelope.buffer(.6);metal=[];zones=[];holes=[]
    for item in [*b.GetTracks(),*(p for f in fps.values() for p in f.Pads()),*b.GetDrawings(),*(s for f in fps.values() for s in f.GraphicalItems())]:
        if not bbox(item).intersects(clip):continue
        if isinstance(item,k.PAD) and item.GetDrillSize().x:
            # Bounding box may be wider than the drill; deliberately conservative for shafts below new SMT.
            holes.append(bbox(item).intersection(clip))
        if not item.IsOnLayer(k.F_Cu):continue
        metal.append(poly(item,k.F_Cu).intersection(clip))
    for z in b.Zones():
        if z.IsOnLayer(k.F_Cu) and z.GetIsRuleArea():zones.append(m.shape(z.Outline()).intersection(clip))
        elif z.IsOnLayer(k.F_Cu):zones.append(m.shape(z.GetFilledPolysList(k.F_Cu)).intersection(clip))
    def grow(gs):return union_all(gs).buffer(.25)
    explicit=free.difference(grow(metal+holes));filled=explicit.difference(grow(zones));profile=outline.bounds
    return {'mode':mode,'baseline_sha256':OLD_SHA,'measured_native_sha256':sha(board or control),'grid_step_mm':.25,'clearance_screen_mm':.25,
      'outline_bounds':list(profile),'outline_native_chord_mm2':round(outline.area,5),'outline_saving_mm2':0,'before_transfer_site_mm2':round(orig.area,4),'old_K301_bounds':list(parts['K301'].bounds),
      'after_K301_site_bounds':list(relay.bounds),'after_K301_site_mm2':round(relay.area,4),'after_transfer_site_mm2':round(after.area,4),'new_site_net_saving_mm2':round(orig.area-after.area,4),'old_only_mm2':round(diff.area,4),'new_only_mm2':round(extra.area,4),'old_only_outside_other_top_sites_mm2':round(free.area,4),
      'outside_buffered_pads_shaft_explicit_tracks_vias_mm2':round(explicit.area,4),'grid_witness_explicit':largest_rect(explicit),'outside_buffered_all_F_copper_mm2':round(filled.area,4),'grid_witness_all_F_copper':largest_rect(filled),'held':['route/spread and thermal','hole/land insertion, underside access','enclosure/wetting/inrush/fault','cannot cut outline from a top pocket'],'release':False}

if __name__=='__main__':
    ap=argparse.ArgumentParser(description=__doc__);ap.add_argument('--board',type=Path);ap.add_argument('--out',type=Path);ap.add_argument('--ids',nargs=5,default=list('12345'),help='native pad numbers in TE pin order');ap.add_argument('--historical-board',type=Path,default=BOARD,help='control board for a projection only (pinned SHA)');a=ap.parse_args();d=json.dumps(measurement(a.board,a.ids,a.historical_board),indent=2)+'\n'
    if a.out:a.out.write_text(d)
    else:print(d,end='')
