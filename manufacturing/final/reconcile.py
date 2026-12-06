#!/usr/bin/env python3
"""Reconcile populated boards, not section BOMs. Offline; outputs explicitly not machine instructions."""
import argparse, collections, csv, hashlib, json, os, subprocess, tempfile
from pathlib import Path
from xml.etree import ElementTree as ET
import pcbnew as K

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]

def readcsv(path):
    with path.open(newline='') as f: return list(csv.DictReader(f))

def writecsv(path, rows):
    with path.open('w', newline='') as f:
        w = csv.DictWriter(f, list(rows[0]), lineterminator='\n'); w.writeheader(); w.writerows(rows)

def require(ok, msg):
    if not ok: raise ValueError(msg)

def indexed(rows, key):
    d = {r[key]: r for r in rows}; require(len(d)==len(rows), 'duplicate '+key); return d

def sha(p): return hashlib.sha256(p.read_bytes()).hexdigest()

def export(path, tmp):
    subprocess.run(['kicad-cli','sch','export','netlist','--format','kicadxml','-o',str(tmp),str(path)],check=True)
    return ET.parse(tmp)

def xmlpins(tree):
    return {(p.get('ref'),p.get('pin')): n.get('name').replace('/','{slash}') if n.get('name').startswith('unconnected-') else n.get('name')
            for n in tree.findall('.//nets/net') for p in n.findall('node')}

def mm(x): return f'{x/1000000:.6f}'

def display_nets(x):
    return {n.get('name'): sorted(p.get('ref')+'.'+p.get('pin') for p in n.findall('node')) for n in x.findall('.//nets/net') if n.get('name').startswith(('HDMI0_','HDMI1_'))}

def run(board, sch, out, selections_file=None):
    require(subprocess.check_output(['kicad-cli','version'],text=True).strip()=='10.0.8' and K.GetBuildVersion().startswith('10.0.8'),'KiCad version must be 10.0.8')
    out.mkdir(parents=True,exist_ok=True)
    with tempfile.TemporaryDirectory(dir=os.environ.get('TMPDIR','/var/tmp')) as d:
        x=export(sch,Path(d)/'actual.xml'); orig=export(ROOT/'vendor/argo-v2/KiCad/argo-v2.kicad_sch',Path(d)/'original.xml')
    b=K.LoadBoard(str(board)); fplist=list(b.GetFootprints()); fps={f.GetReference():f for f in fplist}; require(len(fps)==len(fplist),'duplicate pcb ref')
    comps={c.get('ref'):c for c in x.findall('.//components/comp')}; mechanical={'H1','H2','H3','H4','MODULE1'}
    require(set(fps)==set(comps)|mechanical,'unexpected schematic/board-only refs')
    nets=xmlpins(x); landmap={}; pads=[]; poses=[]; bom=[]; group=collections.defaultdict(list); selections_file=selections_file or HERE/'selections.csv'; selections=indexed(readcsv(selections_file),'ref'); catalog=indexed(readcsv(HERE/'catalog.csv'),'LCSC Part')
    for ref,fp in sorted(fps.items()):
        c=comps.get(ref); fpname=fp.GetFPIDAsString(); pos=fp.GetPosition(); numbered=[p for p in fp.Pads() if p.GetNumber()]; found=collections.defaultdict(list)
        for p in numbered:
            name=p.GetNumber(); net=p.GetNetname(); loc=p.GetPosition(); found[name].append(p)
            require(nets.get((ref,name))==net,'pad/net mismatch '+ref+'.'+name); landmap[ref,name]=net
            pads.append(dict(ref=ref,pad=name,net=net,pcb_x_mm=mm(loc.x),pcb_y_mm=mm(loc.y),drill_x_mm=mm(p.GetDrillSize().x),drill_y_mm=mm(p.GetDrillSize().y),copper_x_mm=mm(p.GetSize().x),copper_y_mm=mm(p.GetSize().y),type={K.PAD_ATTRIB_PTH:'pth',K.PAD_ATTRIB_SMD:'smd',K.PAD_ATTRIB_CONN:'edge'}.get(p.GetAttribute(),'other')))
        pcb_only=ref in mechanical; props={p.get('name') for p in c.findall('property')} if c is not None else set()
        dnp=fp.IsDNP(); copper=fpname.startswith('TestPoint:')
        if not pcb_only:
            require(c.findtext('value')==fp.GetValue() and c.findtext('footprint')==fpname,'sch/pcb value or footprint '+ref)
            require(dnp==('dnp' in props),'DNP mismatch '+ref)
            require(copper==('exclude_from_bom' in props), 'unexpected excluded part '+ref)
        require(not pcb_only or (fp.GetAttributes()&K.FP_BOARD_ONLY and not numbered),'electrical board-only part '+ref)
        side='Bottom' if fp.IsFlipped() else 'Top'; cat='board-only' if pcb_only else 'copper only' if copper else 'DNP' if dnp else 'fit'
        s=selections.get(ref,{}); require(bool(s)==(cat=='fit'),'selection coverage '+ref)
        if s:require((s['footprint'],s['cad_value'])==(fpname,c.findtext('value')),'stale selection '+ref)
        lcsc=s.get('lcsc',''); catpart=catalog.get(lcsc,{})
        if lcsc:require(catpart and catpart['MFR.Part'].casefold()==s['mpn'].casefold(),'catalog/MPN mismatch '+ref)
        if s:require(s['mpn'] and s['manufacturer'],'unresolved MPN '+ref)
        hasth=any(p.GetAttribute()==K.PAD_ATTRIB_PTH and max(p.GetDrillSize().x,p.GetDrillSize().y)>=500000 for p in numbered)
        hassmd=any(p.GetAttribute()==K.PAD_ATTRIB_SMD for p in numbered)
        method=('NO PLACE' if cat!='fit' else 'SMT+shell PTH' if hasth and hassmd else 'secondary PTH' if hasth else 'SMT')
        marker=next((k for k in ('A1','A1B12','1','11','K') if k in found),next(iter(sorted(found)),'')); markerp=found[marker][0].GetPosition() if marker else None
        poses.append(dict(ref=ref,side=side,pcb_x_mm=mm(pos.x),pcb_y_mm=mm(pos.y),kicad_rotation_deg=f'{fp.GetOrientationDegrees():.6f}',orientation_witness_pad=marker,pad_x_mm=mm(markerp.x) if marker else '',pad_y_mm=mm(markerp.y) if marker else '',source='native anchor; not verified nozzle centroid',method=method,assembly_rotation='not released' if cat=='fit' else 'n/a'))
        if pcb_only:continue
        native=lambda n:c.findtext(f"./fields/field[@name='{n}']",'')
        row=dict(ref=ref,sheet=c.find('sheetpath').get('names'),value=c.findtext('value'),footprint=fpname,population=cat,place_method=method,manufacturer=s.get('manufacturer',''),candidate_mpn=s.get('mpn',''),lcsc=lcsc,catalog_package=catpart.get('Package',''),catalog_stock_snapshot=catpart.get('Stock',''),native_mpn=native('Manufacturer Part'),native_lcsc=native('Supplier Part'),basis=s.get('basis',''),condition=s.get('needs','no item to procure'),sourcing='HOLD / review' if s else 'do not procure'); bom.append(row)
        if s:group[(s['manufacturer'],s['mpn'],lcsc,catpart.get('Package',''),fpname)].append(ref)
    require(set(landmap)==set(nets),'XML pad missing in board');require(set(selections)=={r['ref'] for r in bom if r['population']=='fit'},'unused selection')
    require({r['ref'] for r in bom if r['population']=='DNP'}=={'J301'},'guard-bypass DNP changed')
    vendor=display_nets(orig); final=display_nets(x);hdmi=[]
    for key in sorted(vendor):
        before=vendor[key];after=final.get(key,[])
        if key.startswith('HDMI0_'):require(before==after and len(before)==2 and any(i.startswith('HDMI1.') for i in before),'HDMI0 change '+key)
        else:require(len(before)==1 and before[0].startswith('CN2.'),'unexpected vendor second HDMI breakout')
        hdmi.append(dict(net=key,vendor_endpoints=' '.join(before),assembled_same_name_endpoints=' '.join(after),assembled_physical_nets=' '.join(sorted({landmap[tuple(p.split('.'))] for p in before}))))
    require(len(hdmi)==24,'HDMI source coverage')
    writecsv(out/'bom-per-ref.csv',bom);writecsv(out/'placement-review.csv',poses);writecsv(out/'lands.csv',pads);writecsv(out/'hdmi.csv',hdmi)
    writecsv(out/'grouped-materials.csv',[dict(manufacturer=m,candidate_mpn=p,lcsc=l,catalog_package=cp,footprint=f,qty_per_pcb=len(refs),refs=' '.join(refs)) for (m,p,l,cp,f),refs in sorted(group.items())]);
    stats=dict(board_sha256=sha(board),sheet_sha256={p.name:sha(p) for p in sorted(sch.parent.glob('*.kicad_sch'))},selections_sha256=sha(selections_file),catalog_sha256=sha(HERE/'catalog.csv'),schematic_refs=len(comps),board_only=len(mechanical),numbered_land_instances=len(pads),distinct_ref_pads=len(nets),named_nets=len(set(nets.values())),population=dict(collections.Counter(r['population'] for r in bom)),assembly=dict(collections.Counter(r['method'] for r in poses)),side=dict(collections.Counter(r['side'] for r in poses if r['method']!='NO PLACE')),lcsc_matched=sum(bool(r['lcsc']) for r in bom),result='engineering reconciliation only; NOT RELEASED')
    (out/'summary.json').write_text(json.dumps(stats,indent=2)+'\n'); print(json.dumps(stats,indent=2));return stats

if __name__=='__main__':
    a=argparse.ArgumentParser();a.add_argument('--board',type=Path,default=ROOT/'hardware/tidyboard/tidyboard.kicad_pcb');a.add_argument('--sch',type=Path,default=ROOT/'hardware/tidyboard/tidyboard.kicad_sch');a.add_argument('--out',type=Path,default=HERE/'data');a.add_argument('--selections',type=Path,default=HERE/'selections.csv');args=a.parse_args();run(args.board,args.sch,args.out,args.selections)
