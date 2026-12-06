"""Surgical route ledger: cuts old terminal fanouts, plus only specified same-width bypasses on retained nets."""
import json
from pathlib import Path
import pcbnew as k

def prepare(b,f):
    xy=lambda p:(p.x/1e6,p.y/1e6)
    F,B,I2,I3=k.F_Cu,k.B_Cu,k.In2_Cu,k.In3_Cu
    pin={i:xy(f.FindPadByNumber(i).GetPosition()) for i in '12345'}
    net={i:f.FindPadByNumber(i).GetNetname() for i in pin}
    jobs=[]
    def job(net,layer,width,start,end): jobs.append((net,layer,width,start,end))
    # Direct feed preserved on F+B with independent Kelvin/guard sense branches, not an inner-power-plane jumper.
    for l,w in ((F,4.0),(B,2.4)):job(net['2'],l,w,(165.3,166.55),pin['2'])
    job(net['2'],F,.25,(154.163636,168.818182),pin['2']);job(net['2'],F,.25,(162.06,168.79),pin['2'])
    # Bring the low-current Inner3 sense stub onto F.Cu before the BMS gate. Not a high-current jumper.
    via=k.PCB_VIA(b); via.SetNetCode(f.FindPadByNumber('2').GetNetCode()); via.SetPosition(k.VECTOR2I(162060000,168790000));via.SetWidth(700000);via.SetDrill(350000);b.Add(via)
    job(net['4'],I2,2.6,(159.2,167.918),pin['4']);job(net['3'],I3,2.4,(157.6,160.36),pin['3'])
    job(net['1'],I2,.2,(162.075,185.605),pin['1']);job('GND',I3,.2,(156.15,186.95),pin['5'])
    # All endpoints CAD coordinates, unchanged widths. Cut contiguous chains only, retain every same-net via and all drill diameters.
    spans=[('+5V',I2,1.5,(153.12,163.68),(158.24,173.28)),('+5V',B,1.4,(153.12,164.0),(158.368,172.704)),('+PACK_PROTECTED',I3,.65,(152.15,171.147),(164.45,162.885)),('/battery/CHG',I3,.2,(153.2296,171.267),(182.74,152.575))]
    retained=list(b.GetTracks()); to_remove=set()
    for n,l,w,start,end in spans:
        segs=[t for t in retained if not isinstance(t,k.PCB_VIA) and t.GetNetname()==n and t.GetLayer()==l and t.GetWidth()==round(w*1e6)];adj={}
        for t in segs:
            a,z=xy(t.GetStart()),xy(t.GetEnd());adj.setdefault(a,[]).append((z,t));adj.setdefault(z,[]).append((a,t))
        queue=[start]; prev={start:None}
        for v in queue:
            if v==end:break
            for z,t in adj[v]:
                if z not in prev:prev[z]=(v,t);queue.append(z)
        assert end in prev and prev[end]; v=end
        while v!=start:v,t=prev[v];to_remove.add(t.m_Uuid.AsString())
        job(n,l,w,start,end)
    job(net['2'],I3,.25,(161.729167,168.7875),(162.06,168.79))
    for t in retained:
        if isinstance(t,k.PCB_VIA):continue
        n=t.GetNetname();l=t.GetLayer();a,z=xy(t.GetStart()),xy(t.GetEnd()); ymin=min(a[1],z[1]);ymax=max(a[1],z[1]);xmax=max(a[0],z[0]);ends=(a,z)
        drop=(n==net['3'] and ((l==F and ymin>=160) or (l==I3 and ymin>=160.36))) or (n==net['4'] and ((l==F and ymin>170) or (l==I2 and ymin>=167.918)))
        drop|=n==net['2'] and (((l in (F,B)) and (162.75,166.55) in ends) or (l==F and ymin>=166.55 and ymax<=168.818182 and xmax<=162.75 and (min(a[0],z[0])>=154.163636)) or (l==I3 and (162.75,166.55) in ends))
        drop|=n=='GND' and (155.25,186.55) in ends and l in (I2,I3)
        drop|=n==net['1'] and (162.75,186.55) in ends and l==I2
        if drop or t.m_Uuid.AsString() in to_remove:b.Remove(t)
    return jobs,retained

def apply(b,f,routefile):
    jobs,retain=prepare(b,f); routes=json.loads(Path(routefile).read_text()); assert len(routes)==len(jobs)
    tovec=lambda p:k.VECTOR2I(*(round(v*1e6) for v in p))
    for (n,l,w,a,z),path in zip(jobs,routes):
        assert tuple(path[0])==a and tuple(path[-1])==z
        for a,z in zip(path,path[1:]):
            if a==z:continue
            t=k.PCB_TRACK(b);t.SetNetCode(b.FindNet(n).GetNetCode());t.SetLayer(l);t.SetWidth(round(w*1e6));t.SetStart(tovec(a));t.SetEnd(tovec(z));b.Add(t)
    return retain
