"""Remove only displaced copper that physically clashes, then prune dangling stubs. Never edit pads, constraints, or source netlist."""
from pathlib import Path
import pcbnew as k,subprocess,os,json,sys,uuid,hashlib,collections
O=Path(os.environ['TMPDIR']); B=O/'project/tidyboard.kicad_pcb';D=O/'clean';D.mkdir(exist_ok=True);L=json.loads((O/'layout.json').read_text());new={str(uuid.uuid5(uuid.NAMESPACE_URL,'eight-core/1/'+r[0])) for r in L['new_routes']};h=lambda:hashlib.sha256(B.read_bytes()).hexdigest();log=[]
for i in range(40):
 J=D/'drc.json';subprocess.run(['kicad-cli','pcb','drc','--format','json','--severity-all','--schematic-parity','-o',str(J),str(B)],stdout=subprocess.DEVNULL,check=True);j=json.loads(J.read_text());b=k.LoadBoard(str(B));ts={t.m_Uuid.AsString():t for t in b.GetTracks()};bad=set();h0=h();v=j['violations'];collision={'tracks_crossing','shorting_items','solder_mask_bridge','hole_to_hole','clearance','hole_clearance','copper_edge_clearance'};clashes=[x for x in v if x['type'] in collision];sel=clashes or [x for x in v if x['type'] in ('via_dangling','track_dangling')];
 def rank(x):
  t=ts[x];n=t.GetNetname();return (x in new,any(s in n for s in ['PCIE','HDMI','CTX','CRX','USB31','TX','RX']),not isinstance(t,k.PCB_VIA),-t.GetLength(),x)
 for row in sorted(sel,key=lambda z:(z['type'],str(z['items']))):
  ids={it['uuid'] for it in row['items']} & ts.keys()
  if not ids or ids & bad:continue
  bad.add(min(ids,key=rank))
 log.append(dict(i=i,sha256=h0,records=len(v),types=dict(collections.Counter(x['type'] for x in v)),unconnected=len(j['unconnected_items']),parity=len(j['schematic_parity']),removed=sorted(bad)));print(i,len(v),len(j['unconnected_items']),len(bad),flush=True)
 if not bad:break
 for x in bad:t=ts[x];b.Remove(t);t.thisown=False
 b.BuildConnectivity();k.ZONE_FILLER(b).Fill(b.Zones());assert k.SaveBoard(str(B),b)
(D/'history.json').write_text(json.dumps(log,indent=1)+'\n')
