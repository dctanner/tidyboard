#!/usr/bin/env python3
"""Verify saved integrated pin identities, real conductive islands, retained artwork and guard boundaries. Does not waive release gates."""
import csv,collections,re,json,xml.etree.ElementTree as ET,subprocess,os
from compose import D,H,W,k,load,kid,kids,val,file,modules,mapped,rr
from pathlib import Path
C=D/'checks';C.mkdir(exist_ok=True);b=k.LoadBoard(str(D/'tidyboard.kicad_pcb'));b.BuildConnectivity();conn=b.GetConnectivity();P={};nets=collections.defaultdict(set);fps={f.GetReference():f for f in b.GetFootprints()}
def xml(s):
 p=W/(s.stem+'.xml');subprocess.run(['kicad-cli','sch','export','netlist','--format','kicadxml','-o',p,s],check=True);return ET.parse(p)
def nname(n):return n.replace('/','{slash}') if n.startswith('unconnected-') else n
def pins(tree):return {(d.get('ref'),d.get('pin')):nname(n.get('name')) for n in tree.findall('.//nets/net') for d in n.findall('node')}
def table(n,header,rows):
 with (C/n).open('w') as f:w=csv.writer(f,lineterminator='\n');w.writerow(header);w.writerows(rows)
x=xml(D/'tidyboard.kicad_sch');schem=pins(x);assert set(fps)=={c.get('ref') for c in x.findall('.//components/comp')}|{'MODULE1','H1','H2','H3','H4'}
for r,f in fps.items():
 for p in f.Pads():
  if p.GetNumber():
   n=p.GetNetname();key=r,p.GetNumber();assert n==schem[key];P[key]=p;nets[n].add(p.m_Uuid.AsString())
assert set(P)==set(schem)
for key,p in P.items():
 n=p.GetNetname()
 if n in nets:
  hits={t.m_Uuid.AsString() for t in conn.GetConnectedItems(p) if t.GetClass()=='PAD' and t.GetNumber()};assert hits==nets.pop(n),(key,n,len(hits))
rows=[];keys=set()
for m in modules:
 for (r,i),old in sorted(pins(xml(file(m,'sch'))).items()):
  if m=='usb-argo' and r=='J699':continue
  new=mapped(m,old)
  if (m,r)==('usb-argo','U12'):
   from host_eco import MAP
   i=MAP[i][0] # map by pin function, not footprint-pad coincidence
   if i=='6':assert new=='unconnected-(U12-FAULT#-Pad4)';new='unconnected-(U12-FLT-Pad6)'
  key=(rr(m,r),i);assert key not in keys and new==schem.get(key),(m,key,new,schem.get(key));keys.add(key);rows.append((m,r,i,old,key[0],new))
for i in ('1','2'):
 key='C117',i;assert key not in keys and schem[key]==schem['C107',i] and P[key].GetPosition()==P['C107',i].GetPosition() and fps['C117'].IsFlipped();keys.add(key);rows.append(('joined-input-bank','C117',i,schem[key],'C117',schem[key]))
assert keys==set(P);table('all-pins.csv',['section','source_ref','pad','source_net','assembled_ref','assembled_pcb_net'],rows)
cm=list(csv.DictReader((H/'carrier/cm5-pads.csv').open()));assert sorted(int(r['cm5_module_pin']) for r in cm)==list(range(1,201))
for r in cm:
 p=P[r['connector'],r['footprint_pad']];assert p.GetNetname()==r['net'] and tuple(p.GetPosition())==tuple(round(float(r['pcb_'+ax+'_mm'])*1e6) for ax in 'xy')
paths=[]
def same(r,i,*dest):
 p=P[r,str(i)];reached={v.m_Uuid.AsString() for v in conn.GetConnectedItems(p)}
 for s,j in dest:assert P[s,str(j)].m_Uuid.AsString() in reached,(r,i,s,j);paths.append((r,i,s,j,p.GetNetname()))
for row in csv.DictReader((H/'usb-argo/evidence/orientations.tsv').open(),delimiter='\t'):
 cn=row['CN2_footprint_pad'];j=row['connector'];land=row['receptacle_pad'];t=row['internal_transfer'];assert P['CN2',cn].GetNetname()==row['cm5_net'] and P[j,land].GetNetname()==row['cable_net'];assert next(r['cm5_module_pin'] for r in cm if r['connector']=='CN2' and r['footprint_pad']==cn)==row['cm5_module_pin']
 if t=='direct copper':same('CN2',cn,(j,land))
 else:
  a,z=re.fullmatch(r'U22\.(\d+)↔(\d+)',t).groups();same('CN2',cn,('U22',a));same('U22',z,(j,land))
for j,cc,rc in [('J611','U22',(2,1)),('J530','U530',(11,13))]:
 for side,p in zip('AB',rc):same(j,side+'5',(cc,p))
same('J610','A5',('R6',1));same('J610','B5',('R7',1));same('J301',1,('Q900',3));same('Q900',2,('TP500',1),('TP510',1));same('TP512',1,('U905',5));same('U905',6,('J800',2));same('J301',2,('J800',1),('U500',3));same('U500',4,*[('CN1',i) for i in range(57,63)],('U530',2),('J102',1),('U12',2));same('CN2',95,('U530',6),('Q601',1));same('CN1',77,('Q902',3));same('CN1',23,('TP906',1));same('CN1',73,('U800',2));same('CN1',75,('U801',4));same('CN1',42,('U800',5),('U801',5));assert fps['J301'].IsDNP();assert [P[r,i].GetNetname() for r,i in [('J301','1'),('TP500','1'),('TP512','1'),('J800','2')]]==['+PACK_PROTECTED','+PACK_RUN','+12V_SERVO','SERVO_12V_SW'];assert {key for key,p in P.items() if p.GetNetname()=='SERVICE_VBUS_ISO'}=={('J610','A4B9'),('J610','B4A9')};table('paths.csv',['from','pin','to','pin','physical_net'],paths)
def geo(t):return(t.GetClass(),tuple(t.GetLayerSet().Seq()),tuple(t.GetStart()),tuple(t.GetEnd()),tuple(t.GetMid()) if isinstance(t,k.PCB_ARC) else None,(t.GetWidth(k.F_Cu),t.GetDrillValue()) if isinstance(t,k.PCB_VIA) else t.GetWidth())
ident=lambda t:t.m_Uuid.AsString();tracks={ident(t):t for t in b.GetTracks()};ret=[];results={}
from process_redundant import covered,spur
reviewed=set(json.loads((D/'tools/process_scope.json').read_text())['redundant_candidates']) if any(g.GetName()=='Process-reviewed integrated escapes' for g in b.Groups()) else set()
from fit_audit import audit_pcie
from launch_audit import audit
fit=audit_pcie(k.LoadBoard(str(file('carrier','pcb'))),b);assert len(fit)==133
# Check the complete replacement geometry before classifying ANY retired source UUID.
si_retired={}
if any(z.GetZoneName()=='Service HS same-face pour setback' for z in b.Zones()):
 import hashlib
 from sexpr import dump
 si=json.loads((H.parent/'manufacturing/si/scope.json').read_text());raw=load(D/'tidyboard.kicad_pcb');found={val(kid(obj,'uuid')[1]):hashlib.sha256(dump(obj).encode()).hexdigest() for kind in ('segment','arc','via') for obj in kids(raw,kind)}
 # Exact J611.A6 terminal via is the one added SI primitive receiving native POFV. Verify both properties, then compare its full geometric record.
 cap='47c7ac59-ed3d-565a-958c-c6249a0c7891';v=next(v for v in kids(raw,'via') if val(kid(v,'uuid')[1])==cap);assert kid(v,'capping')==['capping','yes'] and kid(v,'filling')==['filling','yes'];found[cap]=hashlib.sha256(dump([x for x in v if x not in (['capping','yes'],['filling','yes'])]).encode()).hexdigest()
 assert len(si['added'])==125 and all(found.get(u)==r['digest'] for u,r in si['added'].items());assert len(si['removed'])==90 and not(found.keys()&si['removed'].keys());si_retired=si['removed']
 assert not any(t.GetLayer()==k.In2_Cu and t.GetNetname() in {'USB2_P','USB2_N','USB31_D_P','USB31_D_N'} for t in tracks.values())
terminal,skew=audit(k.LoadBoard(str(file('usb-argo','pcb'))),b);(C/'usb-lengths.json').write_text(json.dumps(skew,indent=2)+'\n')
for mod in ('carrier','usb-argo'):
 src=k.LoadBoard(str(file(mod,'pcb')));original=k.LoadBoard(str(H.parent/'vendor/argo-v2/KiCad/argo-v2.kicad_pcb'));ids={ident(t):geo(t) for t in original.GetTracks()};n=collections.Counter()
 for t in src.GetTracks():
  u=ident(t);net=t.GetNetname();z=tracks.get(u);ok=z is not None and geo(t)==geo(z) and net==z.GetNetname();vendor=ids.get(u)==geo(t);ret.append((mod,u,net,vendor,ok));n['checked']+=1;n['same']+=ok
  if vendor:n['vendor_same']+=ok
  if net.startswith(('PCIE_','HDMI0_')) or (mod=='usb-argo' and net.startswith(('CTX','CRX','USB30_D','USB31_','USB2_'))):
   if not ok and mod=='carrier' and u in fit:n['fit_audited_0.70mm_move' if z is not None else 'fit_move_then_geometric_coverage']+=1
   elif not ok and mod=='usb-argo' and u in terminal:n['new_GCT_terminal_not_retained']+=1
   elif not ok and mod=='usb-argo' and u in si_retired:
    assert z is None and si_retired[u]['net']==net;n['SI_branch_replaced_not_retained']+=1
   elif not ok and si_retired and u=='999db2a3-3d03-47cf-80c5-f5a9c9cf39f0':
    assert z is None and u in reviewed and spur(t,list(src.GetTracks()));n['prior_dead_spur_on_replaced_branch']+=1
   elif not ok:
    assert z is None and u in reviewed,(mod,u,net)
    if covered(t,[*b.GetPads(),*tracks.values()]):n['critical_covered_by_same_net_copper']+=1
    elif spur(t,list(tracks.values())):n['critical_dead_end_spur_removed']+=1
    else:raise AssertionError((mod,u,net,'missing uncovered through geometry'))
   else:n['critical']+=1
 results[mod]=dict(n)
table('artwork.csv',['source','uuid','net','same_vendor_geometry','same_in_assembly'],ret);print(json.dumps(dict(footprints=len(fps),numbered_ref_pads=len(P),named_nets=len(set(schem.values())),cm5=200,usb_orientation_paths=20,physical_joins=len(paths),artwork=results),indent=2));print('Connectivity/retention subset only; see DRC, DFM, retention exclusions and NOT_READY decision.')
