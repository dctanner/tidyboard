"""Bounded local replacement screen, not a routed PCB. Preserve neighbors and foreign-net permanent metal, omit zones and all original candidate G/D/S nets (optimistic). Tested at every half-mm shift in ±4 mm and four native rotations. Report, do not silently certify."""
from pathlib import Path
import sys,json,hashlib,itertools,collections
import pcbnew as k,shapely as s
from shapely.affinity import rotate,translate
R=Path.cwd();W=Path(sys.argv[1]);sys.path.insert(0,str(R/'manufacturing/argo-process'));from plot_check import read_x2,geom,classify
H=R/'hardware/lowz-select/tidyboard.kicad_pcb';h=lambda p:hashlib.sha256(p.read_bytes()).hexdigest();reg=json.load((W/'cam2/register.json').open());assert h(H)==reg['board_sha256'];b=k.LoadBoard(str(H));xy=lambda v:(v.x/1e6,v.y/1e6);poly=lambda ps:s.union_all([s.Polygon([xy(p) for p in ps.COutline(i).CPoints()])for i in range(ps.OutlineCount())]);F={f.GetReference():f for f in b.GetFootprints()};cys={r:poly(f.GetCourtyard(k.F_Cu)) for r,f in F.items()if not f.IsFlipped()};L=k.FootprintLoad('/usr/share/kicad/footprints/Package_TO_SOT_SMD.pretty','TO-252-2');L.SetPosition(k.VECTOR2I(0,0));L.BuildCourtyardCaches();met=collections.defaultdict(list);film=next((W/'cam2/films').glob('*.gtl'));assert h(film)==reg['films_sha256'][film.name]
for o,a in read_x2(film):
 if classify(o)=='pour':continue
 n=(a.get('.N') or ('?',))[0];q=geom(o);met[n].append(q)
from shapely.affinity import scale
out={}
for r in ['Q101','Q102']:
 f=F[r];x,y=xy(f.GetPosition());nets={p.GetNetname()for p in f.Pads()if p.GetNumber()};obs={key:v for key,v in cys.items()if key!=r and not v.is_empty and v.distance(s.Point(x,y))<16};roi=s.box(x-16,-y-16,x+16,-y+16);metal={n:scale(s.union_all([v for v in vv if roi.intersects(v)]),xfact=1,yfact=-1,origin=(0,0)) for n,vv in met.items() if n not in nets};metal={n:v for n,v in metal.items() if not v.is_empty};rows=[]
 protected=s.union_all(list(metal.values()));vi=list(v for v in b.GetTracks() if isinstance(v,k.PCB_VIA) and abs(v.GetPosition().x/1e6-x)<13 and abs(v.GetPosition().y/1e6-y)<13);wrong={pin:s.union_all([s.Point(*xy(v.GetPosition())).buffer(v.GetWidth(k.F_Cu)/2e6,quad_segs=24) for v in vi if v.GetNetname()!=f.FindPadByNumber(pin).GetNetname()]) for pin in ('1','2','3')};spaced=0;barrel_safe=0;nearest=None
 for deg in (0,90,180,270):
  L.SetOrientationDegrees(deg);yard=poly(L.GetCourtyard(k.F_Cu));pads=s.union_all([poly(p.GetEffectivePolygon(k.F_Cu))for p in L.Pads()if p.GetNumber()]);
  for i,j in itertools.product(range(-8,9),repeat=2):
   dx,dy=i/2,j/2;c=translate(yard,x+dx,y+dy);t=translate(pads,x+dx,y+dy);cl={key:v.intersection(c).area for key,v in obs.items() if v.intersects(c)};cu={key:v.intersection(t).area for key,v in metal.items()if v.intersects(t)};rows.append((cl,cu,deg,dx,dy))
   if not cl and not cu and t.distance(protected)>=.2:
    spaced+=1;gd={p.GetNumber():translate(poly(p.GetEffectivePolygon(k.F_Cu)),x+dx,y+dy).distance(wrong[p.GetNumber()]) for p in L.Pads() if p.GetNumber()};barrel_safe+=min(gd.values())>=.2
    if nearest is None or min(gd.values())>nearest[0]:nearest=[min(gd.values()),deg,dx,dy,gd]
 best=min(rows,key=lambda rr:(len(rr[0]),len(rr[1]),sum(rr[1].values()),sum(rr[0].values()),rr[3]**2+rr[4]**2));out[r]=dict(poses=len(rows),native_courtyard_clear=sum(not rr[0]for rr in rows),yard_and_foreign_metal_clear=sum(not(rr[0]or rr[1])for rr in rows),clear_with_0p2mm_foreign_copper_spacing=spaced,also_keeps_all_different_net_via_lands_at_0p2=barrel_safe,best_wrong_net_via_spacing=nearest,best=dict(courtyard_intersections_mm2=best[0],foreign_metal_intersections_mm2=best[1],native_rotation=best[2],dx=best[3],dy=best[4]),native_center_mm=[x,y]);
print(json.dumps(dict(native_sha256=h(H),film_sha256=h(film),candidate='TO-252-2 DPAK possible adapter-site NCE0125AK; approximate land, not exact matched package certification',sites=out,scope='G/D/S nets and pours wholly ignored, other visible front permanent metal only; zero assumed spacing for copper check. DRC/reroute still required. Not a global fit impossibility proof.'),indent=2))
