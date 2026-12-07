#!/usr/bin/env python3
"""Validate electrical intent from exported schematic and actual pad names (NOT tracks).
Usage: /usr/bin/python3 check-pins.py hardware/lowz-select [hardware/audio-select]
Run after sourcing KiCad 10.0.8 env.sh. Original files never opened for writing.
"""
from pathlib import Path
import hashlib,json,os,shutil,subprocess as sp,sys,tempfile,xml.etree.ElementTree as ET
import pcbnew as pcb
assert str(pcb.GetBuildVersion()).startswith('10.0.8')
D=Path(__file__).resolve().parent
T=Path(os.environ['TMPDIR']).resolve(); assert T!=Path('/tmp') and Path('/tmp') not in T.parents and D.parents[1] not in T.parents
paths=list(map(Path,sys.argv[1:])); assert len(paths) in (1,2)
# (GPIO, module pin, Argo footprint pad, J105 contact, U1000 D/A/B switch contacts)
lanes=[(18,49,76,6,4,2,3,'CLK','BCLK'),(19,26,13,1,7,5,6,'WS','WS'),(20,27,87,2,9,11,10,'RX','RX'),(21,25,88,3,12,14,13,'TX','TX')]
heads=[19,20,21,24,'GND',18,27,25,'GND','+3V3','GND','GND']
def sha(path):return hashlib.sha256(path.read_bytes()).hexdigest()
def gp(n):return f'GPIO{n}' if isinstance(n,int) else n
base={f'J105.{i}':gp(n) for i,n in enumerate(heads,1)}
for pin,contact,net in [(39,78,'+3V3'),(42,84,'+3V3'),(43,86,'+3V3'),(86,29,'GPIO16'),(25,50,'GPIO17'),(23,46,'GPIO22'),(77,47,'GPIO23'),(12,24,'GPIO26'),(29,58,'GPIO2'),(28,56,'GPIO3'),(73,55,'GPIO14'),(75,51,'GPIO15')]+[(p,m,gp(x)) for x,m,p,*_ in lanes]:
    assert contact==(2*pin if pin<=50 else 201-2*pin)
    base[f'CN1.{pin}']=net
base.update({'TP906.1':'GPIO22','R916.1':'GPIO22','TP905.1':'GPIO23','Q902.3':'GPIO23','R915.2':'GPIO23'})
cand=dict(base)
for gpio,m,p,j,d,a,b,h,n in lanes:
    cand.update({f'J105.{j}':'J105_'+h,f'U1000.{a}':'J105_'+h,f'U1000.{d}':gp(gpio),f'U1000.{b}':'/Audio/AUD_'+n})
def cnet(net,*pins):
    for i in pins: cand[i]=net
for n,grp in {'AUD_SELECT':'R1000.2 R1001.1 U1000.1','AUD_WS':'R1003.1 U1004.3 U1002.14','AUD_BCLK':'R1002.1 U1004.1 U1002.16','MIC_WS':'U1004.4 U1001.1','MIC_BCLK':'U1004.6 U1001.4','AUD_TX':'R1007.1 U1002.1','MIC_SD':'U1001.6 U1005.3 R1005.1','MIC_MID':'U1005.1 R1008.2 R1009.1','MIC_2V5':'U1001.5 U1003.5 U1004.5 R1008.1 C1001.1 C1002.1 C1008.1 C1009.1','RX_RESTORED':'U1005.5 R1004.1','AUD_RX':'R1004.2','BTL_RAW_P':'U1002.9 FB1000.1','BTL_RAW_N':'U1002.10 FB1001.1','SPK_P':'J1000.2 FB1000.2 C1005.1','SPK_N':'J1000.1 FB1001.2 C1006.1'}.items(): cnet('/Audio/'+n,*grp.split())
cnet('GPIO17','U1002.4','R1006.1'); cnet('+3V3','U1000.16','U1002.7','U1002.8','R1000.1','U1003.1','U1003.3','U1005.4','C1010.1',*[f'C100{i}.1' for i in (0,3,4,7)])
cnet('GND','U1000.8','U1000.15','U1001.2','U1001.3','U1002.3','U1002.11','U1002.15','U1002.17','J1000.MP','U1003.2','U1004.2','U1005.2','U1005.6','C1010.2',*[f'C100{i}.2' for i in range(10)],*[f'R100{i}.2' for i in (1,2,3,5,6,7,9)])
argo_path=D.parents[1]/'vendor/argo-v2/KiCad/argo-v2.kicad_pcb'
argo=pcb.LoadBoard(str(argo_path)); donor={f.GetReference():{str(p.GetNumber()):str(p.GetNetname()) for p in f.Pads()} for f in argo.GetFootprints() if f.GetReference() in ('CN1','SPI')}
assert donor['SPI']=={str(i):gp(n) for i,n in enumerate(heads,1)}
for gpio,m,p,*_ in lanes: assert donor['CN1'][str(p)]==gp(gpio)
report=[dict(project='vendored Argo v2',pcb_sha256=sha(argo_path),prior_header='SPI',header_pad_checks=12,cm_lane_checks=4)]
for i,d in enumerate(paths):
    with tempfile.TemporaryDirectory(dir=T) as t:
        # KiCad CLI may write project sidecars. Never touch a sibling workspace.
        tmp=Path(t); proj=tmp/'project'; shutil.copytree(d,proj)
        xml=tmp/'nets.xml'; sp.run(['kicad-cli','sch','export','netlist','--format','kicadxml','-o',xml,proj/'tidyboard.kicad_sch'],check=True)
        r=ET.parse(xml); sch={f"{x.get('ref')}.{x.get('pin')}":n.get('name') for n in r.findall('.//nets/net') for x in n.findall('node')}
        if i:
            changed={k for k,v in before.items() if k not in sch or sch[k]!=v}
            assert changed=={'J105.1','J105.2','J105.3','J105.6'},changed
            assert '750R' in r.findtext(".//components/comp[@ref='R1006']/value",'')
            for k in (2,5,6,12,13): assert sch[f'U1002.{k}'].startswith('unconnected-')
            assert r.find(".//components/comp[@ref='R1000']/property[@name='dnp']") is not None,'unexpected default SEL population'
        else:
            before=sch
            spare=[n for n in range(2,28) if len([p for p,v in sch.items() if v==gp(n)])==1]
            assert spare==[4,5,6,7,8,9,10,11,12,13,16,17,26],spare
        board=proj/'tidyboard.kicad_pcb'; obj=pcb.LoadBoard(str(board)); pads={}
        for f in obj.GetFootprints():
            for p in f.Pads(): pads.setdefault(f'{f.GetReference()}.{p.GetNumber()}',set()).add(str(p.GetNetname()))
        exp=cand if i else base
        for k,v in exp.items():
            assert sch.get(k)==v,('SCH',k,v,sch.get(k));assert pads.get(k)=={v},('PCB pad',k,v,pads.get(k))
        if i:
            for k in (2,5,6,12,13): assert pads[f'U1002.{k}']=={sch[f'U1002.{k}']}
        report.append(dict(project=d.name,pcb_sha256=sha(board),pin_checks=len(exp)+(5 if i else 0),incumbent_pin_name_changes=sorted(changed) if i else [],base_single_pad_GPIOS=spare if not i else None,j105=[sch[f'J105.{j}'] for j in range(1,13)],audio_schematic_sha256=sha(proj/'audio.kicad_sch') if i else None))
print(json.dumps(report,indent=2))
