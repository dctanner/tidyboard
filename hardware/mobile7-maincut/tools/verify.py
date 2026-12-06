#!/usr/bin/env python3
"""Native geometry, CAM, join inventory and adversarial bound checks. No measured data."""
from design import *
import pcbnew as k, sys, json, math, hashlib, re, itertools, subprocess, tempfile, csv, xml.etree.ElementTree as ET
OUT=Path(sys.argv[1]);OUT.mkdir(parents=True,exist_ok=True);base=root.parent/'size25-six';sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest();assert sha(base/'tidyboard.kicad_pcb')=='fc8a07c546285d876cad1a3d0f1eba0ed5c3009cfdfbfa03d3549a4eac1c081a'
b=k.LoadBoard(str(root/'maincut.kicad_pcb'));assert b.GetCopperLayerCount()==6
for ref,p in parts.items():
    a=b.FindFootprintByReference(ref);assert a and a.GetFPIDAsString()==p.fp
    for num,_,n,_ in p.pins:
        pad=a.FindPadByNumber(num);assert pad and (pad.GetNetname()==n if n else 'unconnected' in pad.GetNetname()),(ref,num,n)
assert not any(n in {pd.GetNetname() for a in b.GetFootprints() for pd in a.Pads()} for n in ['RAW_NEG','B-'])
pts={n:sum(1 for t in b.GetTracks() if t.GetClass()=='PCB_VIA' and t.GetNetname()==n) for n in ['RUN_IN','RUN_OUT','FIVE_IN','FIVE_OUT']};assert min(pts.values())>=6
zones={z.GetNetname()+' '+b.GetLayerName(z.GetLayer()):round(z.GetFilledArea()/1e12,3) for z in b.Zones() if z.GetNetname() in pts};assert len(zones)==16 and min(zones.values())>26
geom={'region_mm':[40,23.6], 'courtyard_area_both_faces_mm2':round(sum(a.GetCourtyard(k.B_Cu if a.IsFlipped() else k.F_Cu).Area() for a in b.GetFootprints())/1e12,2),'footprints':len(parts),'smd_placed':sum(not p.startswith('TP') for p in parts),'vias':sum(t.GetClass()=='PCB_VIA' for t in b.GetTracks()),'segments':sum(t.GetClass()=='PCB_TRACK' for t in b.GetTracks()),'current_vias':pts,'copper_fills_mm2':zones}
# One U905 EN node: any one low veto defeats the HIGH command. No pullup added at EN.
# Assert actual parent pin inventory below when reading the carrier XML.
rs,rd=4747.,21780.;en_high=2.40*rd/(rd+rs)-10e-6/(1/rs+1/rd);en_floating=22220*10e-6
assert en_high>1.223 and en_floating<.45 and (3.45-.10)/4653<.00073
# Worst-direction untrimmed analog stack. Operating die 0..85C; includes qualified stress budget not a post-fab test result.
# REF total 0.20%; two threshold resistors each 0.30%; amplifier gain 0.4% + 60*45ppm + screened 0.33% stress = 1.0%; offset incl temp/PSRR/CMRR 0.025 A.
def threshold(rt,rb,hyst=False,high=True):
    x=[]
    for v,t,d,r,vo,e,g,o in itertools.product([4.096*.998,4.096*1.002],[rt*.997,rt*1.003],[rb*.997,rb*1.003],[990,1010],([3.1,3.45] if high else [0,.30]) if hyst else [0],[-.005,.005],[.99,1.01],[-.025,.025]):
        ref=(v/t+(vo/r if hyst else 0))/(1/t+1/d+(1/r if hyst else 0));x.append(((ref+e)/.4-o)/g)
    return [round(min(x),4),round(max(x),4)]
hard=threshold(21.5,100);slow=threshold(42.2,100);warn=threshold(49.9,100,True);recover=threshold(49.9,100,True,False)
rth=1/(1/(49.9*.997)+1/(100*.997));hmin=((3.1-.30)*rth/(1010+rth)-.002)/(.4*1.01) # shared channel, 2mV allowed short-term offset change
assert hard[0]>8.15 and slow[0]>6.90 and warn[0]>6.67 and hmin>.20
times=[]
for R,C,v,leak,initial,th in itertools.product([.985e6,1.015e6],[1.7e-6,2.43e-6],[4.096*.998,4.096*1.002],[-.15e-6,.15e-6],[0,.20],[2.025,2.072]):
    asym=v-R*leak;times.append(-R*C*math.log((asym-th)/(asym-initial)))
# Current in cA floor division adds <.01A: INCLUDED in full end-to-end measurement allocation. Include bypass current/alias in same allowance.
baseA=6.78+.08;peakA=7.81+.08;grant_s=.920/.988+.003;tail_s=.024/.988+.004;cool_s=10.4/1.012-.003
rms=math.sqrt(((10-grant_s)*baseA**2+grant_s*peakA**2)/10);assert grant_s+tail_s<1 and cool_s>10 and rms<7 and min(times)>grant_s
bounds={'analog_A':{'warning_assert':warn,'warning_release':recover,'same_unit_min_hyst':round(hmin,4),'slow_backstop':slow,'fast_cut':hard},'RC_persistent_s':[round(min(times),4),round(max(times),4)],'qualified_service':{'base_max_A':baseA,'peak_max_A':peakA,'max_grant_s':grant_s,'post_inhibit_trip_s':tail_s,'spacing_min_s':cool_s,'any_10s_max_RMS_A':rms},'typical_package_W_per_sensor':{str(i):round(i*i*.0045,4) for i in [7,8,9,11,15]}}
xml=OUT/'baseline.xml';subprocess.run(['kicad-cli','sch','export','netlist','--format','kicadxml','-o',str(xml),str(base/'tidyboard.kicad_sch')],check=True);old={n.get('name'):sorted(p.get('ref')+'.'+p.get('pin') for p in n) for n in ET.parse(xml).findall('nets/net')};xml.unlink();assert set(old['G9_EN12'])=={'R916.2','R917.1','Q903.3','Q904.3','U905.1'};joins={}
for net,source,src,dst in [('+PACK_PROTECTED',['Q301.2','U301.4','C303.1'],'TP940.1','TP941.1'),('+5V',['U500.4','C501.1'],'TP942.1','TP943.1')]:
    assert set(source)<set(old[net]);joins[net]={'sever_all_old_copper':True,'source_land':src,'source_nodes':source,'load_land':dst,'load_nodes':sorted(set(old[net])-set(source))}
joins['parallel']={'TP944.1':'G9_AON5 @ U900.3','TP945.1':'GND @ U903.7 (protected return only)','TP946.1':'G9_CLEAR @ U903.1','TP947.1':'G9_EN12 @ U905.1','TP948.1':'PARK_N to independent stop arbiter (new; NOT G9_WARN_OK)','TP950.1':'G9_CORE_ON @ U903.5','TP955.1':'+3V3 @ R915.1','TP956.1':'MOBILE_OK @ motor TP964.1'}
joins['optional_witness']={'TP949.1':'Leave unjoined; optionally connect motor TP967.1 M_SIGNED for instrumentation only. Not sampled by RUN governor.'};joins['motor_command_series']={'isolate':'R916.1 from old GPIO22 SERVO_ENABLE. No parallel host bypass.','source':'old GPIO22 command -> motor TP962.1','drive':'motor TP963.1 TO_R916 -> R916.1 ONLY. Keep R916.2, Q903/Q904, R917 and U905.1 together on G9_EN12 with TP947.1 open drain.'}
for name,obj in [('geometry',geom),('bounds',bounds),('joins',joins)]: (OUT/(name+'.json')).write_text(json.dumps(obj,indent=2,sort_keys=True)+'\n')
print(json.dumps(bounds,indent=2));print('PASS native footprint + pin parity, 6-layer copper/joins, qualified numerical envelope')
