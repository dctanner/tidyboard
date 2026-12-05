"""Exhaustive CM5R5 projected-solid audit on keyed assembly (not a free-height plane).
Drawings and procurement/assembly assumptions: mechanical/KEYED-STACK.md.
"""
import csv
from pathlib import Path
from shapely.geometry import box
import pcbnew as k
D=Path(__file__).resolve().parents[1]
# Component drawing thickness upper bound (or conservative acceptance allocation).
# Add a separate 0.10 mm installed standoff on every SMT body, incl. connectors.
HEIGHT={}
for names,mpn,h in [('R46','RC0201FR-07200KL',.26),('R47','RC0201FR-07910KL',.26),('R48','0201WMF4701TEE',.26),('R53','RC0201FR-0710KL',.26),('R601','RC0402FR-07499KL',.40),('R602 R603','RC0402FR-07100KL',.40),('R6 R7','0603WAF5101T5E',.55),('R12','0603WAF1202T5E',.55),('C601 C602','CGA2B3X7R1H104K050BB',.55),('U22','HD3SS3220RNHR',.80),('U7','RT9742GGJ5',1.),('C30','GRM21BR71A106KE51L',1.45),('J101','HC-FPC-05-20-16RLTAG',2.15),('J104','TF-123-ARP9H15',1.70)]:
 for r in names.split():HEIGHT[r]=(mpn,h)
TAIL={'SW3':('TS35CA 250gf 031',.5+.15),'J610':('TYPEC-304J-BCP16',2+.10),'J611':('USB4081-03-A',1.6+.25)}
def all_intersections(b,fs,geom,clear,objections,sw):
 material={r['ref']:r['mpn'] for r in csv.DictReader((D.parents[1]/'manufacturing/final/selections.csv').open())};module=geom['MODULE1'].buffer(.2,join_style='mitre');bodies={};tails=[];pegs=[];mates={};pcb_min=1.44;fillet=.35;standoff=.10
 for r,f in sorted(fs.items()):
  if f.IsDNP():continue
  if r in ('CN1','CN2'):
   assert f.IsFlipped() and f.GetValue()==material[r]=='10164227-1004A1RLF' and len(list(f.Pads()))>=100 and module.intersects(geom[r]);mates[r]=[f.GetX()/1e6,f.GetY()/1e6];continue
  if r=='MODULE1':continue # indexed mounting screws/standoffs; not a soldered lead
  if f.IsFlipped() and r in geom and geom[r].intersects(module):
   if r not in HEIGHT or material.get(r)!=HEIGHT[r][0]:raise ValueError('unbounded CM5 underside body: '+r+' '+str(material.get(r)))
   mpn,h=HEIGHT[r];installed=round(h+standoff,3);bodies[r]=dict(mpn=mpn,installed_max_mm=installed,margin_mm=clear(geom[r],installed));
   if bodies[r]['margin_mm']<0:objections.append(r+' fitted body conflicts with CM5')
  # Iterate plated holes, NPTH locator pegs AND unnumbered retention holes. Treat back-installed
  # PTH separately: its emerging tail faces away from the CM5; its body still goes through above.
  for p in f.Pads():
   if f.IsFlipped() or p.GetDrillSize().x<=0:continue
   bb=p.GetBoundingBox();reg=box(*[v/1e6 for v in (bb.GetLeft(),bb.GetTop(),bb.GetRight(),bb.GetBottom())]);
   if not reg.intersects(module):continue
   npth=p.GetAttribute()==k.PAD_ATTRIB_NPTH
   if npth and r=='J610':mpn=TAIL[r][0];leg=.75+.25 # drawing .75, use even looser ±.25 rather than .XX ±.15
   elif npth:raise ValueError('unbounded locator in module projection: '+r)
   elif r not in TAIL:raise ValueError('unbounded plated through lead: '+r)
   else:mpn,leg=TAIL[r]
   assert material[r]==mpn
   projected=max(0,leg-pcb_min)+(0 if npth else fillet);row=dict(ref=r,pad=p.GetNumber(),xy_mm=[v/1e6 for v in p.GetPosition()],length_max_mm=leg,projection_max_mm=round(projected,3),margin_mm=clear(reg,projected));(pegs if npth else tails).append(row)
   if row['margin_mm']<0:objections.append(r+' tail/peg conflicts with CM5')
 assert len(mates)==2 and abs(sum((a-z)**2 for a,z in zip(mates['CN1'],mates['CN2']))**.5-34)<.01
 return dict(pcb_min_mm=pcb_min,installed_smt_standoff_budget_mm=standoff,added_fillet_budget_mm=fillet,projected_bodies=bodies,projected_plated_lands=tails,projected_locator_pegs=pegs,engaged_mating_interfaces_not_collisions=mates,open_latch_margin_with_standoff_mm=clear(geom['J101'],3.4+standoff),approach_margins_with_standoff_mm={r:clear(sw[r][0],HEIGHT[r][1]+standoff) for r in ['J101','J104']})
