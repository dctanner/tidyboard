"""Optional local force-spreading pass, in-place only on disposable or isolated mobile7-local board. Never run on the two controls."""
import pcbnew as k,sys,math
from pathlib import Path
p=Path(sys.argv[1]);b=k.LoadBoard(str(p));assert b.FindFootprintByReference('R936') and b.FindFootprintByReference('U941').GetValue()=='INA240A4PWR';m=k.FromMM;pt=lambda x,y:k.VECTOR2I(m(float(x)),m(float(y)));xy=lambda p:(p.x/1e6,p.y/1e6)
def z(n,l,pts,pri):
 q=k.ZONE(b);q.SetNet(b.FindNet(n));q.SetLayer(l);q.SetPadConnection(k.ZONE_CONNECTION_FULL);q.SetLocalClearance(m(.20));q.SetMinThickness(m(.2));q.SetAssignedPriority(pri);o=q.Outline();o.NewOutline()
 for x,y in pts:o.Append(m(x),m(y))
 b.Add(q)
# Physically stitch toward the original distributed plane. In1 (primary GND) and the existing USB pair tracks remain untouched.
z('FIVE_IN',k.In2_Cu,[(142,135),(146.5,133.6),(148.15,133.6),(148.15,135.1),(144.4,138.25),(142,138.25)],958)
z('FIVE_IN',k.B_Cu,[(143.5,135.2),(146.5,133.65),(148,133.65),(148,134.8),(144.5,137.8),(143.5,137.8)],958)
for layer in [k.In3_Cu,k.B_Cu]:z('+5V',layer,[(140.4,137),(144.75,133.65),(145.7,133.65),(145.6,134.65),(144.9,135.8),(144.4,139.1)]+([(143.65,141.1),(140.4,141.1)] if layer==k.B_Cu else [(143.3,143.9),(140.4,144.7)]),959)
# Added through holes must fit ALL native foils and drill-clearance; avoid occupied pad lands (POFV not assumed). Local real top pour must reach each added hole.
k.ZONE_FILLER(b).Fill(b.Zones());tracks=list(b.GetTracks());pads=[pp for f in b.GetFootprints() for pp in f.Pads()];qs=list(b.Zones());F=k.F_Cu;L=[k.F_Cu,k.In1_Cu,k.In2_Cu,k.In3_Cu,k.In4_Cu,k.B_Cu];allowed=[q for q in qs if q.GetAssignedPriority() in (955,956)];viaout=[]
def box(q):
 b0=q.GetBoundingBox();b0.Inflate(m(.65));return b0
R=k.BOX2I(pt(140,132),pt(9,13));tracks=[t for t in tracks if box(t).Intersects(R)];pads=[p for p in pads if box(p).Intersects(R)];boxes={id(q):box(q) for q in tracks+pads}
for n,cx,cy in [('FIVE_IN',144.8,136.5),('+5V',142.1,141.5)]:
 for xx,yy in sorted([(x/8,y/8) for x in range(1128,1180) for y in range(1069,1148)],key=lambda pp:(pp[0]-cx)**2+(pp[1]-cy)**2):
  pos=pt(xx,yy)
  if not any(q.GetNetname()==n and q.GetFilledPolysList(F).Contains(pos) for q in allowed):continue
  if any((v.GetPosition()-pos).EuclideanNorm()<m(.85) for v in tracks if isinstance(v,k.PCB_VIA)):continue
  v=k.PCB_VIA(b);v.SetPosition(pos);v.SetViaType(k.VIATYPE_THROUGH);v.SetLayerPair(k.F_Cu,k.B_Cu);v.SetWidth(m(.65));v.SetDrill(m(.30));v.SetNet(b.FindNet(n));s=v.GetEffectiveShape(F);near=lambda q:boxes[id(q)].Contains(pos)
  if any(near(t) and t.GetNetname()!=n and s.Collide(t.GetEffectiveShape(t.GetLayer()),m(.24)) for t in tracks):continue
  if any(near(pp) and any(s.Collide(pp.GetEffectiveShape(l),m(.24)) for l in L if pp.IsOnLayer(l)) for pp in pads):continue
  if any(q.GetIsRuleArea() and q.GetDoNotAllowVias() and q.Outline().Contains(pos) for q in qs):continue
  b.Add(v);tracks.append(v);boxes[id(v)]=box(v);viaout.append((n,xx,yy));
  if sum(i[0]==n for i in viaout)>=8:break
print('new off-pad plane stitches',viaout,flush=True);k.ZONE_FILLER(b).Fill(b.Zones());k.SaveBoard(str(p),b)
