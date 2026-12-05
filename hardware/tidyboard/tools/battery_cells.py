"""Partition the battery at its actual charger/protector/relay interfaces.
Route fragments crossing a functional boundary are explicitly deleted. Re-routes
are required before this can be used on any connected board. All coordinates
are in the native standalone board's axes; no altered schematic/net names.
"""
from collections import defaultdict
import math,re
from compose import k,file,W,load,save,symid,prop,val
cells=('protect','charge','select')
def part(ref):return {'1':'charge','2':'protect','3':'select'}.get(re.sub(r'^[A-Z]+','',ref)[:1]) if not ref.startswith('H') else None
def records(b):
    ps=[(p.GetNetname(),part(f.GetReference()),p.GetPosition().x/1e6,p.GetPosition().y/1e6) for f in b.GetFootprints() for p in f.Pads() if p.GetNumber()];nt=defaultdict(set)
    for n,g,*_ in ps:nt[n].add(g)
    ts={};near={}
    def own(n,pos):
        a=tuple(pos)
        if (n,a) not in near:
            x,y=(i/1e6 for i in a);near[n,a]=min(((px-x)**2+(py-y)**2,g) for net,g,px,py in ps if net==n)[1]
        return near[n,a]
    for t in b.GetTracks():
        n=t.GetNetname();g=nt[n];
        if len(g)==1:ts[t.m_Uuid.AsString()]=next(iter(g));continue
        a=own(n,t.GetStart());c=own(n,t.GetEnd());ts[t.m_Uuid.AsString()]=a if a==c else None
    return ts

def make(name):
    b=k.LoadBoard(str(file('battery','pcb')));groups=records(b)
    doc=load(file('battery','pcb'));tmp=W/(name+'.kicad_pcb');save(tmp,[v for v in doc if not isinstance(v,list) or (v[0]=='footprint' and part(val(prop(v,'Reference')[2]))==name) or (v[0] in ('via','segment','arc') and groups[symid(v)]==name) or v[0] in ('general','layers','setup','version','generator','generator_version','paper','embedded_fonts')]);b=k.LoadBoard(str(tmp))
    boxes=[v.GetBoundingBox(False,False) for v in b.GetFootprints()]+[t.GetBoundingBox() for t in b.GetTracks()];bounds=[math.floor(min(v.GetLeft() for v in boxes)/1e6-.5),math.floor(min(v.GetTop() for v in boxes)/1e6-.5),math.ceil(max(v.GetRight() for v in boxes)/1e6+.5),math.ceil(max(v.GetBottom() for v in boxes)/1e6+.5)];x,y,X,Y=bounds
    return b,(x,y,X-x,Y-y)
if __name__=='__main__':
    for s in cells:
        b,bounds=make(s);print(s,len(list(b.GetTracks())),len(list(b.GetFootprints())),bounds)
