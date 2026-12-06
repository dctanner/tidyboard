"""Replay the 6079edc host ECO onto the 5a87480 compact-control artwork in a NEW directory. No writes to upstream clones, selected carrier or an existing native."""
from pathlib import Path
import sys,uuid,json,shutil,re,types,csv,math
import pcbnew as k
D=Path(__file__).resolve().parent;R=D.parents[1];base=Path(sys.argv[1]).resolve();dst=Path(sys.argv[2]).resolve();assert not dst.exists() and __import__('hashlib').sha256((base/'tidyboard.kicad_pcb').read_bytes()).hexdigest()=='9703ad96ac65ae320f768d867d245674c81c2471ad90879f3c69962f983ec1a6';shutil.copytree(base,dst);bp=dst/'tidyboard.kicad_pcb';lib=dst/'HostBuck.pretty';lib.mkdir(exist_ok=True);uid=lambda s:str(uuid.uuid5(uuid.NAMESPACE_URL,'mobile7/host-buck/'+s));sheet=uid('sheet');root='c0ff6298-3bc0-45c7-9f5b-319c9f0b6639';sys.path.insert(0,str(R/'hardware/guard/tools'));import capture as dr
parts=[];host='HOST5_REG';vin='BUCK_VIN';g='GND';pt=lambda x,y:k.VECTOR2I(round(x*1e6),round(y*1e6)); X,Y=153.5,93.95
pinnames='VIN1 SW CBOOT RBOOT VLDOIN AGND VCC VOUT1 VOUT2 FB AGND RT PG EN NC VIN2 PGND PGND PGND PGND'.split();netseq=[vin,None,None,None,host,g,None,host,host,'HOST_FB',g,'HOST_RT',None,vin,None,vin,g,g,g,g]
def add(r,mpn,fp,pins,dx,dy,rot=0):parts.append(types.SimpleNamespace(ref=r,value=mpn,mpn=mpn,fp=fp,pins=pins,xy=(X+dx,Y+dy),rot=rot))
add('U635','TPSM63606RDLR','HostBuck:RDL0020A',[(str(i),n,v,'power_out' if i==8 else 'passive') for i,(n,v) in enumerate(zip(pinnames,netseq),1)],0,0)
C1='Capacitor_SMD:C_1206_3216Metric';C2='Capacitor_SMD:C_1210_3225Metric';C3='Capacitor_Tantalum_SMD:CP_EIA-7343-31_Kemet-D';RES='Resistor_SMD:R_0402_1005Metric';cx='C3216X7R1H106K160AC';co='GRM32EC81C476ME15L';poly='T530D227M010ATE006';
for r,v,fp,n,m,x,y,a in [('C635',cx,C1,vin,g,-5.6,-2.2,180),('C636',cx,C1,vin,g,5.6,-2.2,0),('C637',co,C2,host,g,-2.5,4.85,0),('C638',co,C2,host,g,2.5,4.85,180),('C639',poly,C3,host,g,-12.25,1.95,0),('C640',poly,C3,host,g,12.25,1.95,180),('R635','43.0k 0.05%',RES,host,'HOST_FB',4.35,1.65,180),('R636','10.0k 0.05%',RES,'HOST_FB',g,4.35,.35,0),('R637','13.0k 1%',RES,'HOST_RT',g,6.6,-.25,0),('C641','GRM1555C1H102JA01D','Capacitor_SMD:C_0402_1005Metric','HOST_FB',host,6.45,1.75,0)]:add(r,v,fp,[('1','1',n,'passive'),('2','2',m,'passive')],x,y,a)
# Pin-1 polarity is positive for polymer; per TI 4226416/B copper top view, Fig. RDL0020A land pattern.
st='(stroke(width 0.05)(type default))';s='(footprint "RDL0020A" (version 20241229)(generator pcbnew)(layer "F.Cu")(attr smd)';s+='(property "Reference" "REF**" (at 0 -3.5)(layer "F.SilkS")(effects(font(size .7 .7)(thickness .1))))(property "Value" "RDL0020A" (at 0 3.5)(layer "F.Fab")(effects(font(size .7 .7)(thickness .1))))';s+='(fp_rect(start -2.5 -2.75)(end 2.5 2.75)'+st+'(fill none)(layer "F.Fab"))(fp_rect(start -2.95 -3)(end 2.95 3)'+st+'(fill none)(layer "F.CrtYd"))';s+='(fp_circle(center -2.5 -2.5)(end -2.42 -2.5)'+st+'(fill solid)(layer "F.SilkS"))'
for i in range(1,21):
 if i<=16:
  j=i if i<9 else 17-i;sign=-1 if i<9 else 1;x=sign*(2 if j in (1,8) else 2.25);y={1:-2.15,8:2.15}.get(j,(j-4.5)*.5);w,h=(1.4,.5) if j in (1,8) else (.9,.25)
 else:x=0;y=(i-18.5)*1.075;w,h=1.58,.875
 s+=f'(pad "{i}" smd roundrect (at {x} {y})(size {w} {h})(layers "F.Cu" "F.Paste" "F.Mask")(roundrect_rratio {min(.05/min(w,h),.25)}))'
s+='(model "${KIPRJMOD}/mechanical/RDL0020A-max-envelope.step" (offset(xyz 0 0 0))(scale(xyz 1 1 1))(rotate(xyz 0 0 0)))';(lib/'RDL0020A.kicad_mod').write_text(s+')\n');
for tp,name,uri in [('sym','HostBuck','HostBuck.kicad_sym'),('fp','HostBuck','HostBuck.pretty')]:
 f=tp+'-lib-table';(dst/f).write_text((base/f).read_text().rstrip()[:-1]+f'\n(lib (name "{name}") (type "KiCad") (uri "${{KIPRJMOD}}/{uri}") (options "") (descr "")))\n')
for fn in ('usb31.kicad_sch','usb-argo.kicad_sch'):(dst/fn).write_text((base/fn).read_text().replace('global_label "+5V"','global_label "'+host+'"').replace('(property "Value" "+5V" (at 177.8','(property "Value" "'+host+'" (at 177.8'))
emb=[];sl=[];syms=[];links=[]
for j,p in enumerate(parts):
 lid='HostBuck:'+p.ref;s,pos,h=dr.sym(p,lid);emb.append(s);sl.append(dr.sym(p,p.ref)[0]);x=round((48+75*((j-1)%4))/1.27)*1.27 if j else 76.2;y=round((105+25*((j-1)//4))/1.27)*1.27 if j else 60.96
 syms.append(f'(symbol(lib_id "{lid}") {dr.at(x,y)}(unit 1)(in_bom yes)(on_board yes)(uuid {uid(p.ref)})'+dr.prop('Reference',p.ref,x,y-h-4.6)+dr.prop('Value',p.value,x,y-h-2.4)+dr.prop('Footprint',p.fp,x,y,True)+f'(instances(project "tidyboard"(path "/{root}/{sheet}"(reference "{p.ref}")(unit 1)))))')
 for (num,_,n,_),(dx,dy,sgn) in zip(p.pins,pos):
  a,b=x+dx,y+dy;edge=a+sgn*2.54;tag=p.ref+'.'+num
  if not n:links.append(f'(no_connect (at {dr.fmt(a)} {dr.fmt(b)})(uuid {uid(tag+"nc")}))');continue
  links.append(f'(wire(pts(xy {dr.fmt(a)} {dr.fmt(b)})(xy {dr.fmt(edge)} {dr.fmt(b)}))(stroke(width 0)(type default))(uuid {uid(tag+"w")}))(global_label "{n}" (shape passive) {dr.at(edge,b,180 if sgn<0 else 0)}(effects(font(size .85 .85))(justify {"right" if sgn<0 else "left"}))(uuid {uid(tag+"l")}))')
(dst/'hostbuck.kicad_sch').write_text(f'(kicad_sch(version 20250114)(generator eeschema)(uuid {uid("capture")})(paper "A2")(lib_symbols '+ '\n'.join(emb)+')\n'+'\n'.join(links+syms)+')\n');(dst/'HostBuck.kicad_sym').write_text('(kicad_symbol_lib(version 20241209)(generator kicad_symbol_editor)\n'+'\n'.join(sl)+')\n');f='tidyboard.kicad_sch';(dst/f).write_text((base/f).read_text().rstrip()[:-1]+f'(sheet(at 120 165)(size 61 18)(stroke(width 0)(type default))(fill(color 0 0 0 0))(uuid {sheet})(property "Sheetname" "hostbuck"(at 120 164 0)(effects(font(size 1.6 1.6))(justify left bottom)))(property "Sheetfile" "hostbuck.kicad_sch"(at 120 184 0)(effects(font(size 1.2 1.2))(justify left top)))(instances(project "tidyboard"(path "/{root}"(page "12"))))))\n')
board=k.LoadBoard(str(base/'tidyboard.kicad_pcb'));N={};m=k.FromMM
def net(n):
 if n not in N:
  t=board.FindNet(n)
  if t is None:t=k.NETINFO_ITEM(board,n);board.Add(t)
  N[n]=t
 return N[n]
xy=lambda p:(p.x/1e6,p.y/1e6);fps={f.GetReference():f for f in board.GetFootprints()};newrefs=[]
for p in parts:
 nick,nm=p.fp.split(':');f=k.FootprintLoad(str(lib if nick=='HostBuck' else Path('/usr/share/kicad/footprints')/(nick+'.pretty')),nm);assert f;f.SetFPID(k.LIB_ID(nick,nm));f.SetReference(p.ref);f.SetValue(p.value);f.SetPosition(pt(*p.xy));f.SetOrientationDegrees(p.rot);f.SetPath(k.KIID_PATH('/'+sheet+'/'+uid(p.ref)));f.Reference().SetVisible(False);board.Add(f);fps[p.ref]=f;newrefs.append(p.ref)
 for num,nm,n,typ in p.pins:
  pd=f.FindPadByNumber(num);pd.SetNet(net(n or f'unconnected-({p.ref}-{nm}-Pad{num})'));pd.SetPinType(typ);pd.SetPinFunction(nm)
for r in ('C532','R530','C531','TP553','C603','U530','U12','C51','R601','R603','R602','R48','U22','C602'):
 for pd in fps[r].Pads():
  if pd.GetNetname()=='+5V':pd.SetNet(net(host))
removed=[]
for t in list(board.GetTracks()):
 if t.GetNetname()!='+5V':continue
 a,b=xy(t.GetStart()),xy(t.GetEnd());L=t.GetLayer();local=lambda p:(p[0]>170 and p[1]<126) or (112<p[0]<129.5 and p[1]<126)
 if (a==b and a in [(141.05,149.37),(140.29,150.51)]) or (L==k.In3_Cu and (141.05,149.37) in (a,b)) or (L==k.In2_Cu and {a,b}=={(172.795,125.9525),(172.352,125.025)}):removed.append(t);board.Remove(t)
 elif local(a) and local(b):t.SetNet(net(host))
 # Remove the entire old long cul-de-sac to J530, retain other spokes at the common hub.
 elif (L==k.B_Cu and t.GetWidth()==m(1.5)) or (L==k.In2_Cu and (min(a[1],b[1])>=148.9 or max(a[0],b[0])>164)) or (L==k.In2_Cu and {a,b}=={(147.415,143.775),(141.2,149.0)}):removed.append(t);board.Remove(t)
# Mechanical peninsula, not in either J530/J611 insertion prism. 9.65mm projection changes bounding-box panel usage.
for e in list(board.GetDrawings()):
 if e.GetLayer()==k.Edge_Cuts and {xy(e.GetStart()),xy(e.GetEnd())}=={(99.4,100.),(186.1,100.)}:board.Remove(e);break
else:raise ValueError('edge')
pts=[(99.4,100),(135.5,100),(135.5,91.85),(137,90.35),(170,90.35),(171.5,91.85),(171.5,100),(186.1,100)]
for a,b in zip(pts,pts[1:]):
 e=k.PCB_SHAPE(board);e.SetShape(k.SHAPE_T_SEGMENT);e.SetStart(pt(*a));e.SetEnd(pt(*b));e.SetLayer(k.Edge_Cuts);e.SetWidth(m(.05));board.Add(e)
def zone(n,L,pts,priority):
 z=k.ZONE(board);z.SetNet(net(n));z.SetLayer(L);z.SetPadConnection(k.ZONE_CONNECTION_FULL);z.SetMinThickness(m(.18));z.SetLocalClearance(m(.22));z.SetAssignedPriority(priority);o=z.Outline();o.NewOutline()
 for a in pts:o.Append(pt(*a))
 board.Add(z)
for L in [k.F_Cu,k.In1_Cu,k.In4_Cu,k.B_Cu]:zone(g,L,[(135.6,90.45),(171.4,90.45),(171.4,102),(135.6,102)],600)
# Broad feeder domain on In3.Cu, not a second path around either port switch. Original +5V zones remain outside host spine.
zone(host,k.In3_Cu,[(135.8,90.65),(171.2,90.65),(171.2,100.5),(178.8,119.0),(180,126),(170.3,126),(146,102.5),(139,102.5),(128.6,119.2),(121.2,124.1),(112.8,124.1),(112.8,114.8),(119.2,110.8),(124,110.8),(135.8,99.6)],601)
zone(vin,k.In2_Cu,[(135.8,90.65),(171.2,90.65),(171.2,99.5),(146,99.5),(146,120),(148.8,125),(148.8,131.6),(145,131.6),(145,126),(141.5,121),(141.5,99.5),(135.8,99.5)],601)
# top sub-domains for short switch loops, routed pin escapes below
for n,xs,ys in [(vin,(-4.9,4.9),(-3.2,-1.78)),(host,(-4.6,4.6),(1.82,5.65))]:zone(n,k.F_Cu,[(X+x,Y+y) for x,y in [(xs[0],ys[0]),(xs[1],ys[0]),(xs[1],ys[1]),(xs[0],ys[1])]],603)
def tr(n,*pts,w=.24,L=k.F_Cu):
 for a,b in zip(pts,pts[1:]):
  t=k.PCB_TRACK(board);t.SetStart(pt(X+a[0],Y+a[1]));t.SetEnd(pt(X+b[0],Y+b[1]));t.SetWidth(m(w));t.SetLayer(L);t.SetNet(net(n));board.Add(t)
def via(n,x,y,diam=.60,dr=.28):
 t=k.PCB_VIA(board);t.SetPosition(pt(X+x,Y+y));t.SetViaType(k.VIATYPE_THROUGH);t.SetLayerPair(k.F_Cu,k.B_Cu);t.SetWidth(m(diam));t.SetDrill(m(dr));t.SetNet(net(n));board.Add(t)
# Capacitor footprints run along X; input AND output caps positive away from PGND, negative toward central copper. External VOUT branch to diode-free, orientation-gated controllers only.
for side in (-1,1):
 for z in [2.15,2.9,4.125]:via(vin,side*z,-2.45)
 for z in [2.15,2.9]:via(host,side*z,2.65)
 for y in (4.45,5.25):via(host,side*3.975,y);via(g,side*1.025,y)
 for y in (-2.5,-1.85):via(g,side*7.075,y)
for y in [-1.6125,-.5375,.5375,1.6125]:
 for x in (-.43,.43):via(g,x,y,.52,.25)
for x in (-15.37,15.37):
 for y in (1.32,1.95,2.58):via(host,x,y)
for x in (-9.13,9.13):
 for y in (1.32,1.95,2.58):via(g,x,y)
tr(host,(-2.25,.25),(-3.07,.25),(-3.07,1.75),(-2.65,2.15));tr(g,(-2.25,.75),(-1.32,.75),(-1.05,.54),(0,.54));tr(g,(2.25,.75),(1.32,.75),(1.05,.54),(0,.54));tr(vin,(2.25,-.75),(2.82,-.75),(3.16,-1.09));via(vin,3.16,-1.09,.5,.25);tr('HOST_RT',(2.25,.25),(2.78,.25),(3.5,-.47),(5.87,-.47),(6.09,-.25));tr('HOST_FB',(2.25,1.25),(3.44,1.25),(3.84,1.65));tr('HOST_FB',(3.44,1.25),(3.44,.75),(3.84,.35));via(host,4.86,1.65,.52,.25);via(g,4.86,.35,.52,.25);via(g,7.11,-.25,.52,.25);tr('HOST_FB',(3.84,1.65),(3.84,2.30),(4.29,2.75),(5.28,2.75),(5.97,2.06),(5.97,1.75));via(host,6.93,1.75,.52,.25)
for z in board.Zones():z.UnFill()
k.ZONE_FILLER(board).Fill(board.Zones());k.SaveBoard(str(bp),board);print('written',bp)
