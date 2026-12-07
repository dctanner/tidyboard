# KiCad-native dual-bias escape, distribution and reinforced load feeds.
import collections
u=0
def add(t,n):
 global u
 t.SetUuid(k.KIID(uid('route/'+str(u))));u+=1;t.SetNet(net(n));b.Add(t);t.SetNet(net(n));ix.insert(t)
def seg(n,l,w,a,c):
 if a==c:return
 t=k.PCB_TRACK(b);t.SetStart(pt(a));t.SetEnd(pt(c));t.SetWidth(round(w*1e6));t.SetLayer(l);add(t,n)
def via(n,a,d=.56,h=.25):
 t=k.PCB_VIA(b);t.SetPosition(pt(a));t.SetViaType(k.VIATYPE_THROUGH);t.SetWidth(round(d*1e6));t.SetDrill(round(h*1e6));add(t,n)
def wire(n,l,a,c,w=.20,step=.2,margin=3):
 try:ps=ix.path(n,l,w,a,c,step,margin)
 except ValueError:return False
 for a0,c0 in zip(ps,ps[1:]):seg(n,l,w,a0,c0)
 return True
def escape(n,a,l=F,prefer=(0,1),w=.2):
 ps=ix.viapos(n,a,l,prefer,.56,w,r=3)
 for a0,c0 in zip(ps,ps[1:]):seg(n,l,w,a0,c0)
 via(n,ps[-1]);return ps[-1]
def must(n,l,a,c,w=.2,step=.15):
 assert wire(n,l,a,c,w,step,4),(n,a,c,w)
def cross(n,a,c,startwidth=.5):
 for w in [startwidth,.36,.22]:
  for l in [L3,L2,Bc,F]:
   if wire(n,l,a,c,w,.30,5):print('cross',n,a,c,l,w,flush=True);return
 raise ValueError(('no crossing',n,a,c))
U=lambda i:loc('U508',i);P=lambda r,i:loc(r,i)
for a,c in [(U(6),P('R508',2)),(P('R508',2),P('R509',1))]:must(FBN,F,a,c,.2,.075)
for i in [1,8,3,4]:must(V,F,U(i),P('C508',1),.2,.12)
invia=escape(V,P('C508',1));cross(V,invia,P('U500',4),.85)
for a in [P('C509',2),P('C508',2),P('R509',2),P('C546',2),P('C547',2)]:escape(G,a)
escape(G,U(2));must(G,F,U(2),P('C508',2),.22,.1)
must(C,F,U(7),P('C509',1),.38,.11);v0=escape(C,U(7),F,(1,0),.32);div=escape(C,P('R508',1));cross(C,div,v0,.30)
west=(115.784,116.18);wc=escape(C,P('C546',1));ec=escape(C,P('C547',1));cross(C,wc,west,.56);cross(C,ec,eastvia,.44);cross(C,v0,west,.72);cross(C,v0,ec,.70)
for dest in [(118.184,115.8),(113.774,118.485)]:cross(C,west,dest,.3)
must(C,Bc,P('R601',1),west,.2,.10)
# Reconnect +5V trunk previously shared at IN2 via; AUX, IN1 remain on +5V.
oldtip=min((q for t in b.GetTracks() if t.GetNetname()==V and t.GetLayer()==L3 for q in [xy(t.GetStart()),xy(t.GetEnd())]),key=lambda p:math.dist(p,(175.397,121.15611)));cross(V,oldtip,(174.077,122.22),.45)
# AUX/CHG no longer connected through the original shared IN2 pin. Use same common input.
aux=escape(V,P('C532',1));cross(V,aux,(174.077,122.22),.45)
# Hot VBUS launch reinforcement: independent broad positive path to both inputs.
for end in [P('C603',1),P('C531',1)]:
 target=escape(V,end,F,(0,-1),.50);cross(V,P('U500',4),target,1.60)
# Reinstate the local +PACK_RUN top-pour island launch without cutting an SI reference foil.
pr='+PACK_RUN';pvr=escape(pr,P('R518',1),F,(0,1),.30);must(pr,L2,pvr,(151.51922,130.00625),.42,.18)
# Finish with known local plane launches. Every via whose annulus intersects a component land is process-marked VIPPO.
pads={l:[p for p in b.GetPads() if p.IsOnLayer(l) and p.GetNumber()] for l in (F,Bc)}
for t in b.GetTracks():
 if not isinstance(t,k.PCB_VIA):continue
 if any(p.GetNetCode()==t.GetNetCode() and p.GetEffectiveShape(l).Collide(t.GetEffectiveShape(l),0) for l,pp in pads.items() for p in pp):t.SetFillingMode(k.FILLING_MODE_FILLED);t.SetCappingMode(k.CAPPING_MODE_CAPPED)
