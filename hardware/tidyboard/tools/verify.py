#!/usr/bin/env python3
"""Audit assembled saved files, not in-memory generation objects. KiCad 10 and Python bindings required."""
import csv,collections,json,gzip,subprocess,xml.etree.ElementTree as ET
from compose import D,H,W,modules,file,rr,mapped,load,walk,val,k,os
C=D/'checks';C.mkdir(exist_ok=True);cli=os.getenv('KICAD_CLI','kicad-cli')
def run(*args):subprocess.run([cli,*map(str,args)],check=True)
def xml(name,sch):
    p=W/(name+'.xml');run('sch','export','netlist','--format','kicadxml','-o',p,sch);x=ET.parse(p);symbols=[a.get('ref') for a in x.findall('components/comp')];assert len(symbols)==len(set(symbols));return {(s.get('ref'),s.get('pin')):(n.get('name').replace('/','{slash}') if n.get('name').startswith('unconnected-') else n.get('name')) for n in x.findall('nets/net') for s in n.findall('node')}
def table(file,header,rows):
    with (C/file).open('w',newline='') as f:w=csv.writer(f,lineterminator='\n');w.writerow(header);w.writerows(rows)
combined={};rows=[];expect=xml('assembled',D/'tidyboard.kicad_sch');b=k.LoadBoard(str(D/'tidyboard.kicad_pcb'));b.BuildConnectivity();con=b.GetConnectivity();index={};fpids=set();physical={};padUUID={}
for fp in b.GetFootprints():
    ref=fp.GetReference();assert ref not in fpids;fpids.add(ref)
    for p in fp.Pads():
        if not p.GetNumber():continue
        key=ref,p.GetNumber();index[key]=p;assert physical.setdefault(key,p.GetNetname())==p.GetNetname();padUUID[p.m_Uuid.AsString()]=key
for m in modules:
    for (r,i),old in sorted(xml(m,file(m,'sch')).items()):
        new=mapped(m,old);key=rr(m,r),i;assert key not in combined;combined[key]=new;rows.append((m,r,i,old,key[0],new,expect.get(key),physical.get(key)))
assert combined==expect==physical,[(key,combined.get(key),expect.get(key),physical.get(key)) for key in (combined.keys()|expect.keys()|physical.keys()) if not combined.get(key)==expect.get(key)==physical.get(key)][:20];table('all-pins.csv',('section','source_ref','pad','source_net','assembled_ref','mapped_net','assembled_schematic_net','assembled_pcb_net'),rows)
# Parent-child symbol path, not only matching RefDes. Use graph existence plus native schematic parity below.
schids=[val(n[1]) for p in D.glob('*.kicad_sch') for n in walk(load(p)) if n[0]=='uuid'];pcbids=[val(n[1]) for n in walk(load(D/'tidyboard.kicad_pcb')) if n[0]=='uuid'];assert len(schids)==len(set(schids)) and len(pcbids)==len(set(pcbids));ids=set(schids)
for f in b.GetFootprints():
    path=f.GetPath().AsString().strip('/');assert not path or all(u in ids for u in path.split('/')),(f.GetReference(),path)
oldrows=list(csv.DictReader((H/'carrier/cm5-pads.csv').open()));cm=[]
for row in oldrows:
    r,i=row['connector'],row['footprint_pad'];p=index[r,i];n=physical[r,i];assert row['net']==n;cm.append((r,i,row['cm5_module_pin'],n,f'{p.GetPosition().x/1e6:.6f}',f'{p.GetPosition().y/1e6:.6f}'))
assert sorted(int(x[2]) for x in cm)==list(range(1,201));table('cm5-pads.csv',('connector','footprint_pad','module_pin','net','x_mm','y_mm'),cm)
assert {p for p,n in physical.items() if n=='GPIO17'}=={('CN1','25')} and {p for p,n in physical.items() if n=='GPIO27'}=={('CN1','24')}
assert physical['CN1','77']==physical['TP905','1']=='GPIO23' and physical['CN1','23']==physical['TP906','1']=='GPIO22'
table('refmap.csv',('scope','ref','final_ref'),sorted({(m,r,dst) for m,r,_,_,dst,*_ in rows}))
def group(r,i):return {padUUID[u.m_Uuid.AsString()] for u in con.GetConnectedItems(index[r,str(i)]) if u.m_Uuid.AsString() in padUUID}
routes=[]
def connected(r,i,*ends):
    g=group(r,i)
    for ref,pin in ends:assert (ref,str(pin)) in g,(r,i,ref,pin);routes.append((r,i,ref,pin,physical[r,str(i)]))
connected('U500',4,*[('CN1',i) for i in range(57,63)],('U530',2),('U540',2));connected('TP500',1,('F500',1),('TP510',1),('U510',7));connected('J301',2,('U500',3),('TP511',1),('J800',1),('CN1',1),('J530','SH'),('J540','SH'));connected('CN1',73,('U800',2));connected('CN1',75,('U801',4));connected('CN1',42,('U800',5),('U801',5),('CN1',43),('CN1',39));connected('CN2',95,('U530',6),('U540',6));connected('TP803',1,('J800',2));
connected('J301',1,('TP900',1),('Q900',3));connected('Q900',2,('TP902',1),('TP500',1),('TP510',1));connected('TP512',1,('U905',5),('TP903',1));connected('U905',6,('TP904',1),('TP803',1),('J800',2),('C911',1));connected('TP901',1,('J301',2),('J800',1));connected('CN1',77,('TP905',1),('Q902',3));connected('CN1',23,('TP906',1));connected('CN1',42,('TP907',1));assert b.FindFootprintByReference('J301').IsDNP()
# Every physical pad (including stacked/duplicate pads), not just a collection of functional joins.
by_net=collections.defaultdict(set)
for uid,pair in padUUID.items():by_net[physical[pair]].add(uid)
for n,uuids in by_net.items():
    p=index[padUUID[next(iter(uuids))]];actual={u.m_Uuid.AsString() for u in con.GetConnectedItems(p) if u.m_Uuid.AsString() in padUUID};assert actual==uuids,(n,len(actual),len(uuids))
for padnum,r,letter in [(17,'J530','6'),(18,'J530','7'),(69,'J540','6'),(68,'J540','7')]:connected('CN2',padnum,(r,'A'+letter),(r,'B'+letter))
assert [physical[r,i] for r,i in [('J301','1'),('TP500','1'),('TP512','1'),('J800','2'),('J201','1'),('J301','2')]]==['+PACK_PROTECTED','+PACK_RUN','+12V_SERVO','SERVO_12V_SW','/battery/RAW_NEG','GND'];assert all(physical[r,i]!='/battery/RAW_NEG' or src=='battery' for src,_,i,_,r,_,_,_ in rows);table('physical-joins.csv',('from_ref','from_pin','to_ref','to_pin','copper_connected_net'),routes)
assert b.GetCopperLayerCount()==6;assert all(t.GetNetname()=='GND' for t in b.GetTracks() if not isinstance(t,k.PCB_VIA) and t.GetLayer() in (k.In1_Cu,k.In4_Cu));assert all(t.GetViaType()==k.VIATYPE_THROUGH for t in b.GetTracks() if isinstance(t,k.PCB_VIA));assert all(z.GetNetname()=='GND' for z in b.Zones() if z.GetLayer() in (k.In1_Cu,k.In4_Cu));
for mode in ('erc','drc'):
    p=W/(mode+'.json');run(*(['sch','erc'] if mode=='erc' else ['pcb','drc','--schematic-parity','--refill-zones']),'--severity-all','--format','json','-o',p,D/('tidyboard.kicad_'+('sch' if mode=='erc' else 'pcb')));j=json.loads(p.read_text());(C/(mode+'.json.gz')).write_bytes(gzip.compress(p.read_bytes(),mtime=0));
    if mode=='drc':assert not j['schematic_parity'] and not j['violations'] and not j['unconnected_items']
    else:assert all(v['severity']=='warning' and v['type']=='isolated_pin_label' for s in j['sheets'] for v in s['violations'])
print(f'PASS parity/identity/connectivity: {len(rows)} source and final numbered pin/net assignments; 200 CM5 module pins; {len(routes)} selected end-to-end copper paths; {len(fpids)} footprints. See full native DRC/ERC reports (NOT a release).')
