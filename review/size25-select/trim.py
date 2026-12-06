"""Preserve the entire core baseline. Make straight-track tee contacts explicit; remove only candidate-added copper KiCad still identifies as geometrically dangling. Recheck and refill between removals. Not a connectivity waiver."""
import collections,hashlib,json,math,subprocess,sys,uuid
import pcbnew as k
from pathlib import Path
B,R=map(Path,sys.argv[1:]); root=Path(__file__).resolve().parents[2]; assert not B.resolve().is_relative_to(root); src=root/'exploration/eight-core/jlc08161h/tidyboard.kicad_pcb'; orig=k.LoadBoard(str(src));N=lambda t:t.m_Uuid.AsString(); protected={N(t) for t in orig.GetTracks()}; b=k.LoadBoard(str(B));b.BuildConnectivity(); tracks=list(b.GetTracks()); fresh=[t for t in tracks if N(t) not in protected];sha=lambda:hashlib.sha256(B.read_bytes()).hexdigest();tag='\t(property "FabStack" "JLC08161H-3313")\n';log={'source':sha(),'splits':[],'pruned':[]}
def save():
    b.BuildConnectivity();k.ZONE_FILLER(b).Fill(b.Zones());assert k.SaveBoard(str(B),b); txt=B.read_text();assert tag not in txt;B.write_text(txt.replace('\t(layers\n',tag+'\t(layers\n',1))
# Do not change copper outlines by bridging a clearance: require on-segment to one nanometer and between endpoints.
for t in tracks:
    if t.GetClass()!='PCB_TRACK' or t.GetWidth()<200000:continue  # do not split identity-exempt narrow legacy strokes into new subminimum tracks
    a=k.VECTOR2I(t.GetStart()); c=k.VECTOR2I(t.GetEnd());dx=c.x-a.x;dy=c.y-a.y;L=math.hypot(dx,dy)
    if L==0:continue
    pts=set()
    for o in fresh:
        if N(t)==N(o) or o.GetNetCode()!=t.GetNetCode() or not o.IsOnLayer(t.GetLayer()):continue
        for q in (o.GetStart(),o.GetEnd()):
            ax=q.x-a.x;ay=q.y-a.y; off=abs(ax*dy-ay*dx)/L;dist=(ax*dx+ay*dy)/L
            if off<=1 and 1000<dist<L-1000:pts.add((dist,q.x,q.y))
    if not pts:continue
    pos=[a]
    for _,x,y in sorted(pts):
        if math.hypot(x-pos[-1].x,y-pos[-1].y)>1000:pos.append(k.VECTOR2I(x,y))
    pos.append(c);t.SetEnd(pos[1]);log['splits'].append(N(t));
    for i,(x,y) in enumerate(zip(pos[1:],pos[2:])):
        n=t.Duplicate();n.SetUuid(k.KIID(str(uuid.uuid5(uuid.NAMESPACE_URL,'select-tee/'+N(t)+str(i)))));n.SetStart(x);n.SetEnd(y);b.Add(n)
        if N(t) in protected:protected.add(N(n))
save()
for i in range(20):
    p=R.parent/'trim-drc.json';subprocess.run(['kicad-cli','pcb','drc','--format','json','--severity-all','--schematic-parity','-o',str(p),str(B)],check=True,stdout=subprocess.DEVNULL);j=json.loads(p.read_text());bad={obj['uuid'] for v in j['violations'] if v['type'] in ('track_dangling','via_dangling') for obj in v['items']}; ts={N(t):t for t in b.GetTracks()}; ls=sorted(bad & (ts.keys()-protected));log['pruned'].append({'violations':len(j['violations']),'missing':len(j['unconnected_items']),'ids':ls});
    if not ls:break
    for u in ls:t=ts[u];b.Remove(t);t.thisown=False
    save()
log['board_sha256']=sha(); R.write_text(json.dumps(log,indent=1)+'\n')
