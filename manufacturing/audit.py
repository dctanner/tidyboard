"""Offline BOM + DFM audit of KiCad native projects. Never an order BOM or pick/place file."""
import argparse
import collections
import csv
import os
from pathlib import Path
import subprocess
import xml.etree.ElementTree as ET
import pcbnew as pcb
from catalog import HERE, HW, choices

BASE = {s: HW / d / s for s, d in [('carrier','carrier'),('battery','battery'),('rail5','outputs/rail5'),('servo12','outputs/servo12'),('usbhosts','outputs/usbhosts'),('servo','servo')]}

def write(path, rows, fields=None):
    with path.open('w',newline='') as f:
        w=csv.DictWriter(f,fields or list(rows[0]),lineterminator='\n');w.writeheader();w.writerows(rows)

def require(ok, message):
    if not ok:raise ValueError(message)

def read_csv(path):
    with path.open(newline='') as f:return list(csv.DictReader(f))

def mm(n): return round(n/1e6,4)

def bbox(t): return tuple(mm(i) for i in (t.GetLeft(),t.GetTop(),t.GetRight(),t.GetBottom()))

def native(scope, path, work):
    xml=work/(scope+'.xml'); subprocess.run([os.environ.get('KICAD_CLI','kicad-cli'),'sch','export','netlist','--format','kicadxml','-o',str(xml),str(path.with_suffix('.kicad_sch'))],check=True)
    pos=work/(scope+'-pos.csv'); subprocess.run([os.environ.get('KICAD_CLI','kicad-cli'),'pcb','export','pos','--format','csv','--units','mm','--side','both','--exclude-dnp','-o',str(pos),str(path.with_suffix('.kicad_pcb'))],check=True,stdout=subprocess.DEVNULL)
    placements={}
    for row in read_csv(pos):
        ref=row['Ref'];require(ref not in placements,('duplicate native position',scope,ref));placements[ref]=row
    doc=ET.parse(xml); comps={}
    for c in doc.findall('.//components/comp'):
        ref=c.attrib['ref'];require(ref not in comps,(scope,'duplicate schematic ref',ref));comps[ref]=c
    b=pcb.LoadBoard(str(path.with_suffix('.kicad_pcb')));poly=pcb.SHAPE_POLY_SET();require(b.GetBoardPolygonOutlines(poly,False),'invalid outline '+scope)
    bounds=bbox(poly.BBox()); refs={};lines=[];outer=[];drills=[];ax,ay,bx,by=bounds
    for tr in b.GetTracks():
        if isinstance(tr,pcb.PCB_VIA):drills.append(mm(tr.GetDrillValue()))
        elif tr.GetLayer() in (pcb.F_Cu,pcb.B_Cu):outer.append(mm(tr.GetWidth()))
    for f in sorted(b.GetFootprints(),key=lambda t:t.GetReference()):
        ref=f.GetReference();require(ref not in refs,(scope,'duplicate PCB ref',ref));refs[ref]=f
        c=comps.get(ref);fp=f.GetFPIDAsString(); x,y=f.GetPosition();l,t,r,bot=bbox(f.GetBoundingBox(False)); edge=max(0,ax-l,ay-t,r-bx,bot-by)
        holes=[p for p in f.Pads() if p.GetAttribute()==pcb.PAD_ATTRIB_PTH];pth=len(holes);rings=[mm(min(p.GetSize(pcb.F_Cu).x-p.GetDrillSize().x,p.GetSize(pcb.F_Cu).y-p.GetDrillSize().y)/2) for p in holes]; smd=sum(p.GetAttribute()==pcb.PAD_ATTRIB_SMD for p in f.Pads());
        prop={p.get('name') for p in c.findall('property')} if c is not None else set()
        legit_board_only=c is None and bool(f.GetAttributes() & pcb.FP_BOARD_ONLY)
        purpose='board-only' if legit_board_only else 'do not fit' if f.IsDNP() or 'dnp' in prop else 'no purchase' if f.IsExcludedFromBOM() or 'exclude_from_bom' in prop else 'review for fit'
        lines.append(dict(scope=scope,ref=ref,value=c.findtext('value') if c is not None else f.GetValue(),footprint=fp,parity='board-only' if legit_board_only else 'PCB ONLY' if c is None else 'match' if (c.findtext('footprint') or '')==fp else 'MISMATCH',purpose=purpose,side='bottom' if f.IsFlipped() else 'top',native_x_mm=mm(x),native_y_mm=mm(y),native_deg=round(f.GetOrientationDegrees(),3),exclude_pos=int(f.IsExcludedFromPosFiles()),min_nominal_pth_ring_mm=min(rings,default=''),pad_tech='mixed' if pth and smd else 'PTH' if pth else 'SMT' if smd else 'other',bbox_left=l,bbox_top=t,bbox_right=r,bbox_bottom=bot,bbox_beyond_outline_mm=round(edge,4)))
    for ref in sorted(comps.keys()-refs.keys()):
        c=comps[ref];lines.append(dict(scope=scope,ref=ref,value=c.findtext('value'),footprint=c.findtext('footprint') or '',parity='SCHEMATIC ONLY',purpose='review for fit'))
    fits=[q for q in lines if q['purpose']=='review for fit']; summary=dict(scope=scope,layers=b.GetCopperLayerCount(),nominal_thickness_mm=mm(b.GetDesignSettings().GetBoardThickness()),edge_width_mm=round(bx-ax,3),edge_height_mm=round(by-ay,3),top=sum(q.get('side')=='top' for q in fits),bottom=sum(q.get('side')=='bottom' for q in fits),min_outer_track_mm=min(outer,default=''),outer_tracks_below_0p15=sum(v<.15 for v in outer),min_via_drill_mm=min(drills,default=''),pcb_footprints=len(refs),xml_components=len(comps))
    for row in lines:
        placement=placements.get(row['ref'],{});row.update(native_pos_side=placement.get('Side',''),native_pos_x=placement.get('PosX',''),native_pos_y=placement.get('PosY',''),native_pos_rot=placement.get('Rot',''))
    expected={q['ref'] for q in fits};summary.update(native_pos_rows=len(placements),pos_missing_fit=' '.join(sorted(expected-placements.keys())),pos_nonfit=' '.join(sorted(placements.keys()-expected)))
    return xml, lines, summary

def infer_map(xmlfiles, finalxml, target):
    """Map identical symbol UUIDs; resolve reused UUID only with value+FP. Never guess by ref."""
    def records(path):
        for c in ET.parse(path).findall('.//components/comp'):
            uid=(c.findtext('tstamps') or '').strip()
            if uid: yield uid,c.get('ref'),c.findtext('value'),c.findtext('footprint')
    candidates=collections.defaultdict(list);sources=collections.defaultdict(list)
    for uid,ref,v,fp in records(finalxml):candidates[uid].append((ref,v,fp))
    for scope,xml in xmlfiles.items():
        for uid,ref,v,fp in records(xml):sources[uid].append((scope,ref,v,fp))
    mapped=[]
    for uid,src in sources.items():
        for scope,ref,v,fp in src:
            hits=candidates[uid]
            if len(src)!=1 or len(hits)!=1:
                if sum((a,b)==(v,fp) for _,_,a,b in src)!=1:continue
                hits=[row for row in hits if row[1:]==(v,fp)]
            if len(hits)==1: mapped.append(dict(scope=scope,ref=ref,final_ref=hits[0][0]))
    write(target,sorted(mapped,key=lambda r:(r['scope'],r['ref'])),['scope','ref','final_ref'])


def reconcile(finalxml, assignment, bykey):
    """Explicit identity mapping (no value-based joins); every mapped row carries native value/package evidence."""
    cfinal={}
    for c in ET.parse(finalxml).findall('.//components/comp'):
        ref=c.get('ref');require(ref not in cfinal,('duplicate final ref',ref));cfinal[ref]=c
    maps={};used=set(); problems=[];rows=[]
    for m in read_csv(assignment):
        key=(m['scope'],m['ref']);dest=m['final_ref'].strip();require(key in bykey and key not in maps,('invalid source mapping',key));maps[key]=dest
        if dest:
            require(dest not in used,('duplicate final target',dest));used.add(dest)
    for key,line in sorted(bykey.items()):
        dst=maps.get(key,'');c=cfinal.get(dst);fv=c.findtext('value') if c is not None else '';ff=c.findtext('footprint') if c is not None else ''
        if key not in maps and line['purpose']=='board-only': status='board-only; outside XML'
        elif key not in maps: status='unmapped'
        elif not dst: status='omission requires disposition'
        elif c is None: status='missing final target'
        elif (line['value'],line['footprint'])!=(fv,ff): status='changed value or footprint'
        elif any(p.get('name') in ('dnp','exclude_from_bom') for p in c.findall('property')) != (line['purpose'] in ('do not fit','no purchase')):status='DNP/exclusion differs; review population change'
        else: status='matched'
        if status not in ('matched','board-only; outside XML'):problems.append(f'{key}: {status}')
        rows.append(dict(scope=key[0],ref=key[1],final_ref=dst,status=status,source_value=line['value'],final_value=fv,source_footprint=line['footprint'],final_footprint=ff,supplier_code=line.get('supplier_code','') if status=='matched' else ''))
    for dst in sorted(cfinal.keys()-used):
        c=cfinal[dst];problems.append(f'new final reference: {dst}');rows.append(dict(scope='',ref='',final_ref=dst,status='new final reference; source separately',source_value='',final_value=c.findtext('value'),source_footprint='',final_footprint=c.findtext('footprint'),supplier_code=''))
    return rows,problems

def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--out',type=Path,default=HERE/'review');p.add_argument('--scope',action='append',default=[],metavar='NAME=PROJECT_STEM',help='also audit an additional standalone project');p.add_argument('--final',type=Path,help='optional final KiCad project stem (audit DFM and export XML)');p.add_argument('--final-xml',type=Path,help='alternatively provide exported final XML only');p.add_argument('--refmap',type=Path,help='CSV: scope,ref,final_ref');args=p.parse_args()
    if (args.final and args.final_xml) or (args.refmap and not(args.final or args.final_xml)): p.error('specify at most one final input; --refmap requires a final input')
    scopes=BASE.copy()
    for s in args.scope:
        name,path=s.split('=',1);require(name not in scopes and name!='final' and name.isidentifier(),('invalid scope',name));scopes[name]=Path(path)
    work=HERE/'.work'; work.mkdir(exist_ok=True);args.out.mkdir(parents=True,exist_ok=True)
    rows=[];stats=[];xmlfiles={};cat={r['lookup']:r for r in read_csv(HERE/'catalog.csv')}
    for scope,path in scopes.items():
        xmlfiles[scope],r,st=native(scope,path,work);rows+=r;stats.append(st)
    write(args.out/'placements-review.csv',rows)
    specs=choices(work/'carrier.xml');keys={(r['scope'],r['ref']) for r in rows};require(not specs.keys()-keys,('stale selection',specs.keys()-keys))
    pcba_evidence={r['supplier_code']:r for r in read_csv(HERE/'pcba-evidence.csv')}
    bom=[]
    for r in rows:
        key=(r['scope'], r['ref']);look,basis,gate=specs.get(key,('','','Engineer select to application rating; no validated order code'))
        catrow=cat.get(look,{});code=catrow.get('code',''); action='not a placement' if r['purpose']!='review for fit' else 'manual or secondary operation' if r.get('pad_tech')=='PTH' else 'review hybrid/SMD fixture' if r.get('pad_tech')=='mixed' else 'SMT review'
        if key==('battery','U101') and r.get('pad_tech')=='mixed': action='SMT; PTH features are pad 25 thermal vias'
        service=catrow.get('pcba',''); checked=catrow.get('checked_utc','')
        if service=='not established' and code in pcba_evidence:
            service=pcba_evidence[code]['pcba']; checked=pcba_evidence[code]['checked_utc']
        bom.append(dict(scope=key[0],ref=key[1],value=r['value'],footprint=r['footprint'],purpose=r['purpose'],assembly=action,identity_basis=basis,lookup=look,mpn=catrow.get('mpn','') or (look if basis=='design' else ''),maker=catrow.get('maker',''),supplier_code=code,supplier_package=catrow.get('package',''),library=catrow.get('library',''),preferred=catrow.get('preferred',''),pcba=service,pcba_checked_utc=checked if service not in ('','not established') else '',stock_snapshot=catrow.get('stock_snapshot',''),source=catrow.get('source',''),gate=gate if r['purpose']=='review for fit' else r['purpose']))
    write(args.out/'ref-bom.csv',bom)
    groups=collections.defaultdict(list)
    for r in bom:
        if r['purpose']=='review for fit':groups[(r['supplier_code'],r['mpn'],r['footprint'],r['value'] if not r['supplier_code'] else '')].append(f"{r['scope']}:{r['ref']}")
    write(args.out/'groups.csv',[dict(supplier_code=k[0],mpn=k[1],footprint=k[2],unresolved_value=k[3],qty_across_standalones=len(v),source_refs=' '.join(v)) for k,v in sorted(groups.items())]);problems=[]
    if args.final or args.final_xml:
        xml=args.final_xml
        if args.final:
            xml,fr,fs=native('final',args.final,work);write(args.out/'final-placements-review.csv',fr);stats.append(fs)
        refmap=args.refmap
        if not refmap:
            refmap=args.out/'inferred-refmap.csv'; infer_map(xmlfiles,xml,refmap)
        indexed={(r['scope'],r['ref']):r for r in bom};mapped,problems=reconcile(xml,refmap,indexed);write(args.out/'final-map-review.csv',mapped)
        if args.final:
            problems.extend(f'final {r["ref"]}: {r["parity"]}' for r in fr if r['parity'] not in ('match','board-only'))
            if fs['pos_missing_fit'] or fs['pos_nonfit']:problems.append('final position/population discrepancy')
        fitted=[];finalgroups=collections.defaultdict(list)
        for m in mapped:
            sr=indexed.get((m['scope'],m['ref']),{})
            if (m['status']=='matched' and sr['purpose']!='review for fit') or m['status']=='board-only; outside XML':continue
            # A discrepancy is reported without inheriting the old MPN / supplier code.
            row={k:(v if m['status']=='matched' else '') for k,v in sr.items()};dst=m['final_ref'];row.update(scope=m['scope'],ref=m['ref'],final_ref=dst,match_status=m['status'],value=m['final_value'],footprint=m['final_footprint']);fitted.append(row)
            if m['status']=='matched':finalgroups[(row['supplier_code'],row['mpn'],row['footprint'],row['value'] if not row['supplier_code'] else '')].append(dst)
        write(args.out/'final-purchase-review.csv',fitted,['final_ref','match_status',*bom[0].keys()]);write(args.out/'final-groups.csv',[dict(supplier_code=k[0],mpn=k[1],footprint=k[2],unresolved_value=k[3],qty=len(v),final_refs=' '.join(sorted(v))) for k,v in sorted(finalgroups.items())],['supplier_code','mpn','footprint','unresolved_value','qty','final_refs'])
        if problems:print('\n'.join(problems))
    write(args.out/'boards.csv',stats)
    mismatches=[r for r in rows if r['parity'] not in ('match','board-only')]
    state=f'{len(problems)} final problems' if args.final or args.final_xml else 'final not checked'
    print(f'{len(rows)} standalone refs; {sum(r["purpose"]=="review for fit" for r in bom)} review for fit; {len(mismatches)} footprint discrepancies; {state}')
    return bool(mismatches or problems)

if __name__=='__main__': raise SystemExit(main())
