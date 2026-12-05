#!/usr/bin/env python3
"""Read/measure actual width-controlled trunks from a saved native PCB. Uses
endpoint chains, not pad distances. Bare conductors are examples, NOT an upper
bound on total loop R or thermal proof. No plane/current-sharing credit."""
import argparse,collections,hashlib,heapq,json,math
from pathlib import Path
from compose import D,k,kid,kids,load,val
import sys
sys.path.insert(0,str(Path(__file__).resolve().parents[2]/'guard/tools'))
from pack_contract import branch5,branch12,evaluate,BIAS,BLEED,IMOTOR,IPULSE,I5 as OUTPUT_I5

def run(board):
 b=k.LoadBoard(str(board));stack=kid(kid(load(board),'setup'),'stackup');cu={val(v[1]):float(kid(v,'thickness')[1]) for v in kids(stack,'layer') if val(v[1]).endswith('.Cu')};assert list(cu.values())==[.035,.0152,.0152,.0152,.0152,.035],cu
 # Terminal references include the local DNP J301's still-plated feed/return pads.
 def pad(key):
    r,_,i=key.partition('.');return b.FindFootprintByReference(r).FindPadByNumber(i or '1')
 vias=[t for t in b.GetTracks() if isinstance(t,k.PCB_VIA)];rho=.01724*(1+.00393*(80-20));out=[];contract=evaluate();I5=branch5();Is=branch12(IMOTOR);Ip=branch12(IPULSE);I=contract['pack_steady_A']
 peak=contract['pack_1s_A'];assert math.isclose(peak,I5+Ip+BIAS)
 # Locate the retained Q202 drain return's 2.2-to-6 mm transition by its
 # actual pad datum, not a hard-coded pre-compaction XY coordinate.
 q=pad('Q202.3').GetPosition();ground_tracks=[t for t in b.GetTracks() if t.GetClass()=='PCB_TRACK' and t.GetNetname()=='GND'];ends=lambda t:(tuple(t.GetStart()),tuple(t.GetEnd()));q0=tuple(q);necks=[t for t in ground_tracks if t.GetWidth()==2200000 and q0 in ends(t)];assert len(necks)==1;neck=necks[0];end=next(e for e in ends(neck) if e!=q0);qret='@%.6f,%.6f'%(end[0]/1e6,end[1]/1e6)
 # An offset broad trace can end *inside* the same plated electrode to clear its neighbour.
 # Accept only its physical 6mm end cap covering the PTH centre, corroborated by a same-face
 # copper segment to the pad centre. No series via/zone or invisible waypoint gets credit.
 jp=pad('J301.2');jcenter=tuple(jp.GetPosition());jl=neck.GetLayer();land={e for t in ground_tracks if t.GetLayer()==jl and t.GetWidth()==6000000 for e in ends(t) if jp.GetEffectiveShape(jl).Collide(k.VECTOR2I(*e),0)};assert len(land)==1;je=land.pop();jret='J301.2'
 if je!=jcenter:
    assert math.dist(je,jcenter)<3000000 and any(t.GetLayer()==jl and set(ends(t))=={jcenter,je} and t.GetWidth()>=2100000 for t in ground_tracks);jret='@%.6f,%.6f'%(je[0]/1e6,je[1]/1e6)
 for a,c,n,w,ic,ip in [('Q202.3',qret,'GND',2.2,I,peak),(qret,jret,'GND',6,I,peak),('J301','TP900','+PACK_PROTECTED',4.6,I,peak),('J301.2','TP901','GND',4.6,I,peak),('TP902','TP500','+PACK_RUN',3.6,I5,I5),('TP901','TP501','GND',3.6,I5,I5),('TP902','TP510','+PACK_RUN',3.1,Is,Ip),('TP901','TP511','GND',3.1,Is,Ip),('TP512','TP903','+12V_SERVO',2.1,IMOTOR+BLEED,IPULSE+BLEED),('TP904','J800.2','SERVO_12V_SW',2.1,IMOTOR,IPULSE),('TP901','J800.1','GND',2.4,IMOTOR,IPULSE),('TP904','TP803','SERVO_12V_SW',.55,BLEED,BLEED),('TP500','TP902','+PACK_RUN',2.2,I5,I5),('TP502','@140.7,130','+5V',3,OUTPUT_I5,OUTPUT_I5),('@140.7,130','@140.742,127.881','+5V',1.05,OUTPUT_I5,OUTPUT_I5),('TP502','@140.7,130','+5V',3.6,OUTPUT_I5,OUTPUT_I5),('@140.7,130','@140.742,127.881','+5V',1.5,OUTPUT_I5,OUTPUT_I5)]:
    def pos(r):
        if not r.startswith('@'):return tuple(pad(r).GetPosition())
        x,y=map(float,r[1:].split(','))
        if n=='+5V': # translation registered against the actual CM5 +5V pad/s, not global coordinates
            mod=b.FindFootprintByReference('MODULE1');assert mod.GetOrientationDegrees()==90 and mod.IsFlipped();x+=mod.GetPosition().x/1e6-125.616;y+=mod.GetPosition().y/1e6-124.966
        return round(x*1e6),round(y*1e6)
    start,end=pos(a),pos(c);chains=[]
    for l,thick in zip([k.F_Cu,k.In1_Cu,k.In2_Cu,k.In3_Cu,k.In4_Cu,k.B_Cu],cu.values()):
        adj=collections.defaultdict(list)
        for t in b.GetTracks():
            if isinstance(t,k.PCB_VIA) or t.GetLayer()!=l or t.GetNetname()!=n or t.GetWidth()!=round(w*1e6):continue
            s,e=tuple(t.GetStart()),tuple(t.GetEnd());mm=t.GetLength()/1e6;adj[s].append((mm,e));adj[e].append((mm,s))
        seen=set();todo=[(0,start)]
        while todo:
            d,p=heapq.heappop(todo)
            if p==end:chains.append((d,l,thick));break
            if p in seen:continue
            seen.add(p)
            for m,q in adj[p]:heapq.heappush(todo,(d+m,q))
    assert len(chains)==1,(a,c,chains);d,l,t=chains[0];r=rho*d/(w*t) # mOhm: rho in ohm mm2/m, d in mm
    out.append(dict(start=a,end=c,net=n,layer=k.LayerName(l),length_mm=round(d,3),width_mm=w,thickness_mm=t,R80_mohm=round(r,3),I_A=round(ic,3),drop80_mV=round(ic*r,1),loss80_W=round(ic*ic*r/1000,3),pulse_drop80_mV=round(ip*r,1)))
 fields=[]
 for r in ['TP900','TP901','TP902','TP903','TP904','TP500','TP501','TP502','TP510','TP511','TP512','TP803','TP804']:
    p=pad(r);group=[v for v in vias if v.GetNetname()==p.GetNetname() and (v.GetPosition()-p.GetPosition()).EuclideanNorm()<=1.45e6];drills=[v.GetDrillValue()/1e6 for v in group]
    if not drills and r=='TP803' and b.FindFootprintByReference(r).IsFlipped():
        assert p.GetNetname()=='SERVO_12V_SW' and any(w['start']=='TP904' and w['end']==r and w['layer']=='B.Cu' and w['width_mm']==.55 for w in out)
        fields.append(dict(land=r,n=0,same_face='B.Cu, entire 0.55-mm bias-only path; no series layer transfer or barrel credit'));continue
    assert drills,r
    # D is assumed finished bore for this what-if. Do not confuse drill-tool
    # diameter with guaranteed finished copper or use N*A as verified sharing.
    R=[rho*1.6/(math.pi*((d/2+.020)**2-(d/2)**2)) for d in drills];fields.append(dict(land=r,n=len(group),drill_mm=sorted(set(drills)),barrel_R80_mohm_20um=round(max(R),3),ideal_bank_mohm=round(1/sum(1/v for v in R),3)))
 from compact_pinpaths import measure
 return dict(contract=contract,subcell_paths=measure(b,rho),board_sha256=hashlib.sha256(board.read_bytes()).hexdigest(),stack_mm=cu,Cu_temperature_C=80,rho_ohm_mm2_per_m=rho,steady_pack_A=round(I,4),pulse_pack_A=round(peak,4),trunks=out,via_fields=fields)
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('pcb',nargs='?',default=D/'tidyboard.kicad_pcb',type=Path);a=p.parse_args();print(json.dumps(run(a.pcb),indent=2))
