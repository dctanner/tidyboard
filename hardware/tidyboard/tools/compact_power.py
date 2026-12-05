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
 for a,c,n,w,ic,ip in [('Q202.3','@242,167','GND',2.2,I,peak),('@242,167','J301.2','GND',6,I,peak),('J301','TP900','+PACK_PROTECTED',4.6,I,peak),('J301.2','TP901','GND',4.6,I,peak),('TP902','TP500','+PACK_RUN',3.6,I5,I5),('TP901','TP501','GND',3.6,I5,I5),('TP902','TP510','+PACK_RUN',3.1,Is,Ip),('TP901','TP511','GND',3.1,Is,Ip),('TP512','TP903','+12V_SERVO',2.1,IMOTOR+BLEED,IPULSE+BLEED),('TP904','J800.2','SERVO_12V_SW',2.1,IMOTOR,IPULSE),('TP901','J800.1','GND',2.4,IMOTOR,IPULSE),('TP904','TP803','SERVO_12V_SW',.55,BLEED,BLEED),('TP500','TP902','+PACK_RUN',2.2,I5,I5),('TP502','@140.7,130','+5V',3,OUTPUT_I5,OUTPUT_I5),('@140.7,130','@140.742,127.881','+5V',1.05,OUTPUT_I5,OUTPUT_I5),('TP502','@140.7,130','+5V',3.6,OUTPUT_I5,OUTPUT_I5),('@140.7,130','@140.742,127.881','+5V',1.5,OUTPUT_I5,OUTPUT_I5)]:
    def pos(r):return tuple(round(float(v)*1e6) for v in r[1:].split(',')) if r.startswith('@') else tuple(pad(r).GetPosition())
    # Use the actual end of the power FET's 2.2-mm fanout, not the inherited
    # absolute XY of that junction: a rigid protector move preserves its geometry.
    def terminal(key):
        if key!='@242,167':return pos(key)
        q=pos('Q202.3');legs=[t for t in b.GetTracks() if not isinstance(t,k.PCB_VIA) and t.GetNetname()=='GND' and t.GetLayer()==k.F_Cu and t.GetWidth()==2200000 and q in (tuple(t.GetStart()),tuple(t.GetEnd()))];assert len(legs)==1
        t=legs[0];return tuple(t.GetEnd() if tuple(t.GetStart())==q else t.GetStart())
    start,end=terminal(a),terminal(c);chains=[]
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
    display=lambda name,xy:('@'+','.join(f'{v/1e6:g}' for v in xy) if name.startswith('@') else name)
    out.append(dict(start=display(a,start),end=display(c,end),start_xy_mm=[v/1e6 for v in start],end_xy_mm=[v/1e6 for v in end],net=n,layer=k.LayerName(l),length_mm=round(d,3),width_mm=w,thickness_mm=t,R80_mohm=round(r,3),I_A=round(ic,3),drop80_mV=round(ic*r,1),loss80_W=round(ic*ic*r/1000,3),pulse_drop80_mV=round(ip*r,1)))
 fields=[]
 for r in ['TP900','TP901','TP902','TP903','TP904','TP500','TP501','TP502','TP510','TP511','TP512','TP803','TP804']:
    p=pad(r);group=[v for v in vias if v.GetNetname()==p.GetNetname() and (v.GetPosition()-p.GetPosition()).EuclideanNorm()<=1.45e6];drills=[v.GetDrillValue()/1e6 for v in group];assert drills,r
    # D is assumed finished bore for this what-if. Do not confuse drill-tool
    # diameter with guaranteed finished copper or use N*A as verified sharing.
    R=[rho*1.6/(math.pi*((d/2+.020)**2-(d/2)**2)) for d in drills];fields.append(dict(land=r,n=len(group),drill_mm=sorted(set(drills)),barrel_R80_mohm_20um=round(max(R),3),ideal_bank_mohm=round(1/sum(1/v for v in R),3)))
 from compact_pinpaths import measure
 return dict(contract=contract,subcell_paths=measure(b,rho),board_sha256=hashlib.sha256(board.read_bytes()).hexdigest(),stack_mm=cu,Cu_temperature_C=80,rho_ohm_mm2_per_m=rho,steady_pack_A=round(I,4),pulse_pack_A=round(peak,4),trunks=out,via_fields=fields)
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('pcb',nargs='?',default=D/'tidyboard.kicad_pcb',type=Path);a=p.parse_args();print(json.dumps(run(a.pcb),indent=2))
