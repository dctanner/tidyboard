# Globals supplied by build.py, local helpers operate only on this isolated board.
def loc(r,i):return xy(b.FindFootprintByReference(str(r)).FindPadByNumber(str(i)).GetPosition())
if os.getenv('SHOW_PADS'):
 for p in parts:print(p.ref,[loc(p.ref,z[0]) for z in p.pins]);
ix=Index(b)
def segment(n,L,w,a,c):
 if a==c:return
 t=k.PCB_TRACK(b);t.SetStart(pt(a));t.SetEnd(pt(c));t.SetLayer(L);t.SetWidth(m(w));t.SetNet(b.FindNet(n));b.Add(t);ix.insert(t)
def via(n,a,d=.5,h=.25):
 t=k.PCB_VIA(b);t.SetPosition(pt(a));t.SetViaType(k.VIATYPE_THROUGH);t.SetWidth(m(d));t.SetDrill(m(h));t.SetNet(b.FindNet(n));b.Add(t);ix.insert(t)
def wire(n,a,c,w=.20,L=Bc,step=.18,margin=4):
 try:ps=ix.path(n,L,w,a,c,step,margin)
 except ValueError:print('NO ROUTE',n,a,c,w,L,flush=True);return False
 for a0,c0 in zip(ps,ps[1:]):segment(n,L,w,a0,c0)
 return True
def escape(n,a,L=Bc,d=.50,h=.25,prefer=(0,1),w=.20):
 try:ps=ix.viapos(n,a,L,prefer,d,w,r=3)
 except ValueError:print('NO ESCAPE',n,a,flush=True);return None
 for a0,c0 in zip(ps,ps[1:]):segment(n,L,w,a0,c0)
 via(n,ps[-1],d,h);return ps[-1]
def zone(n,L,x0,y0,x1,y1,priority):
 z=k.ZONE(b);z.SetNet(b.FindNet(n));z.SetLayer(L);z.SetPadConnection(k.ZONE_CONNECTION_FULL);z.SetMinThickness(m(.16));z.SetLocalClearance(m(.22));z.SetAssignedPriority(priority);o=z.Outline();o.NewOutline()
 for a in [(x0,y0),(x1,y0),(x1,y1),(x0,y1)]:o.Append(pt(a))
 b.Add(z)
def farm(n,a,nx,ny,pitch=.66,d=.54,h=.25):
 d=max(.52,d);h=max(.25,h);c=0
 for i in range(nx):
  for j in range(ny):
   q=round(a[0]+(i-(nx-1)/2)*pitch,6),round(a[1]+(j-(ny-1)/2)*pitch,6)
   if any(math.dist((x,y),q)<rd+h/2+.27 for x,y,rd in ix.holes):continue
   if all(ix.clear(n,l,d,q,q)for l in layers):via(n,q,d,h);c+=1
 return c
P=lambda i:loc('U500',i);X,Y=positions['U500']; L2=k.In2_Cu;L3=k.In3_Cu
# Limit new planes to original regulator region; preserve outer signal-reference ground on Inner1/4.
zone(I,L2,141.35,123.,155.95,133.9,88);zone(V,L3,141.5,133.5,155.5,144.6,88)
zone(G,Bc,X-3.65,Y-2.65,X+3.65,Y+3.0,80)
zone(V,Bc,X-5.3,Y+2.82,X+5.35,Y+7.1,88)
for i,a in enumerate([P(21),P(22),P(24),P(25)]):farm(G,a,2,3,.68,.50,.24)
for j in [1,20]:farm(V,P(j),2,2,.63,.52,.24)
for r in ['C501','C503']:
 for j,n in [(1,V),(2,G)]:farm(n,loc(r,j),2,3)
for r in ['C500','C502']:
 for j,n in [(1,I),(2,G)]:farm(n,loc(r,j),2,2,.62,.52,.25)
farm(I,loc('F500',2),3,3,.73,.60,.30);farm(I,P(23),3,1,.68,.47,.22)
for pi,pj,r,cap in [(6,7,'C504','C500'),(15,14,'C505','C502')]:
 wire(I,P(pi),P(pj),.36);wire(I,P(pi),loc(r,1),.35);wire(I,loc(r,1),loc(cap,1),.65);wire(I,P(pi),P(23),.44);farm(I,loc(r,1),1,1,.62,.45,.22)
 for ii in ([8,9] if pi==6 else [12,13]):wire(G,P(ii),P(24 if pi==6 else 25),.36)
 wire(G,loc(r,2),P(8 if pi==6 else 13),.28);escape(G,loc(r,2))
# FB network and separate sense lines. Wire returns, reference and defaults; do not tap any unprotected power rail.
def pairs(n,rows,w=.20,L=Bc):
 for (ra,pa),(rb,pb) in rows:wire(n,loc(ra,pa),loc(rb,pb),w,L)
pairs(FB,[(('U500',2),('R500',2)),(('R500',2),('R501',1))]);pairs(SN,[(('U500',3),('R501',2)),(('R501',2),('R505',1))]);pairs(SP,[(('R500',1),('R504',2))]);pairs(S,[(('U500',18),('R502',1))]);pairs(M,[(('U500',19),('R503',1))]);
for pi in [4]:escape(G,P(pi))
for r in ['R502','R503','R505']:escape(G,loc(r,2))
wire(V,loc('R504',1),P(1),.24);wire(V,loc('R506',1),loc('C603',1),.26,F);wire(G,loc('R507',1),loc('C603',2),.26,F)
for n,r,ri,lr,li in [(SP,'R506',2,'R500',1),(SN,'R507',2,'R501',2)]:
 a=escape(n,loc(r,ri),F);c=escape(n,loc(lr,li),Bc)
 if a and c:
  for lc in [L2,L3,k.In4_Cu,k.In1_Cu]:
   if wire(n,a,c,.20,lc,.38,7):break
# Ensure original high-current transfer pad group has direct physical launch into new output pour.
for origin in [P(20),loc('C503',1)]:
 z=escape(V,origin,Bc,.60,.30,(0,1),.35)
 if z:wire(V,z,(146.215,134.99),.80,L3,.20,7)
wire(V,P(1),P(20),.9);wire(G,loc('C501',2),loc('C503',2),1.1);wire(G,loc('C503',2),(151.25,139.665),.65);wire(G,loc('C503',2),P(22),.8);wire(G,loc('R502',2),loc('R503',2),.24);wire(G,loc('R502',2),P(22),.24);wire(V,loc('C501',1),(142.415,136.525),1.0);wire(V,loc('C501',1),P(1),.55);wire(V,loc('C503',1),P(20),.55)

