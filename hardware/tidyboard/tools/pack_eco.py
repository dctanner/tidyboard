#!/usr/bin/env python3
"""Apply only the pack/CM5 native ECO to a saved composed checkout. Idempotent;
no PCB API round-trip, random UUIDs, DRC preference, signal track or donor edits.
Apply after the joined ECOs. Run native refill/parity and regenerate all outputs.
"""
import argparse,csv,re
from pathlib import Path
from sexpr import load,save,dump,kids,kid,q,prop,val,parse
M='10164227-1004A1RLF'; F='TidyJoined:Amphenol_'+M; URL='https://www.amphenol-cs.cn/media/wysiwyg/files/drawing/10164227.pdf'
OLD='CONN-SMD_DF40HC-3.0-100DS-0.4V-51'; V='DF40HC(3.0)-100DS-0.4V(51)'; ORD='RT0603BRD07'
fields={'Value':M,'Footprint':F,'Datasheet':URL,'Manufacturer Part':M,'Manufacturer':'Amphenol Communications Solutions','Supplier Part':'C7435219','Description':'CM5 100-way socket; 4 mm stack. Grouped current qualification REQUIRED.'}
R={'R904':('29.4k','33.2k','29K4','33K2','C705767'),'R907':('34.0k','37.4k','34K','37K4','C326727')}

def resistor(s):
 for old,new,*_ in R.values():s=s.replace(old+' 0.1%',new+' 0.1%')
 return s

def writeif(p,s):
 if not p.exists() or s!=p.read_text():p.write_text(s)

def props(s):
 for key,v in fields.items():s=re.sub(r'(\(property "'+key+r'" )"[^"]*"',lambda x:x[1]+q(v),s)
 return s

def pads(s):
 assert s.count('(size 0.19 0.7)')==100
 return s.replace('(size 0.19 0.7)','(size 0.2 0.7)\n\t\t\t(solder_paste_margin_ratio -0.052786)')

def apply(root):
 d=root/'hardware/tidyboard';g=root/'hardware/guard';m=root/'manufacturing/final'
 # Sockets are dual-row 50x2; local numbering retained to preserve full pin identity.
 orig=(d.parent/'carrier/argo-v2-easyedapro.pretty'/(OLD+'.kicad_mod')).read_text()
 src=re.sub(r'\(model "[^"]+"','(model "${KIPRJMOD}/mechanical/Amphenol-1004-envelope.step"',orig.replace(OLD,F.split(':')[1]))
 writeif(d/'TidyJoined.pretty'/(F.split(':')[1]+'.kicad_mod'),pads(src))
 def board(b):
    if any('(property "Reference" "'+ref+'"' in b for ref in ('CN1','CN2')) and b.startswith('(footprint "argo-v2-easyedapro:'+OLD+'"'):
        return pads(props(b.replace('argo-v2-easyedapro:'+OLD,F))).replace('DF40HC3-100-envelope.step','Amphenol-1004-envelope.step')
    if '(property "Reference" "MODULE1"' in b:return b.replace('CM5-stack3-envelope.step','CM5-stack4-envelope.step')
    return resistor(b) if any('(property "Reference" "'+r+'"' in b for r in R) else b
 p=d/'tidyboard.kicad_pcb';s=p.read_text();s=re.sub(r'(?m)^\t(\(footprint .*?\n\t\))',lambda x:'\t'+board(x[1]),s,flags=re.S);assert s.count('(footprint "'+F+'"')==2;writeif(p,s)
 p=d/'cm5.kicad_sch';doc=load(p);lib=kid(doc,'lib_symbols');olds=[('argo-v2-easyedapro:CM5_CN1_DF40HC','PackCM5:Socket_CN1'),('argo-v2-easyedapro:'+V,'PackCM5:Socket_CN2')]; masters=[]
 for before,after in olds:
    symbol=next(z for z in kids(lib,'symbol') if val(z[1]) in (before,after));symbol[1]=q(after)
    for k,v in fields.items():
        try:prop(symbol,k)[2]=q(v)
        except StopIteration:pass
    for sub in kids(symbol,'symbol'):sub[1]=q(after.split(':')[1]+'_'+val(sub[1]).rsplit('_',2)[1]+'_'+val(sub[1]).rsplit('_',1)[1]);
    master=parse(dump(symbol));master[1]=q(after.split(':')[1]);masters.append(master)
    inst=next(z for z in kids(doc,'symbol') if val(kid(z,'lib_id')[1]) in (before,after));kid(inst,'lib_id')[1]=q(after)
    for k,v in fields.items():prop(inst,k)[2]=q(v)
 save(p,doc); save(d/'PackCM5.kicad_sym',['kicad_symbol_lib',['version','20241209'],['generator','kicad_symbol_editor'],*masters]);p=d/'sym-lib-table';s=p.read_text();
 if '(name "PackCM5")' not in s:writeif(p,s.rstrip()[:-1]+'\n(lib (name "PackCM5") (type "KiCad") (uri "${KIPRJMOD}/PackCM5.kicad_sym") (options "") (descr "CM5R5 mating pin views")))\n')
 for p in [d/'rail5.kicad_sch',root/'hardware/outputs/rail5/rail5.kicad_sch',root/'hardware/outputs/capture.py']:
    writeif(p,p.read_text().replace('5 A compute + 2 × 1.5 A VBUS + VCONN.', '8.5 A TOTAL incl. CM5, both 1.5 A USB hosts and accessories. CM5 contacts: HOLD.'))
 for p in [d/'GuardSymbols.kicad_sym',d/'guard.kicad_sch',g/'GuardSymbols.kicad_sym',g/'guard.kicad_sch',g/'guard.kicad_pcb',g/'tools/design.py',g/'tools/bom.py',g/'bom.csv']:
    s=resistor(p.read_text())
    for r,(_,__,old,new,code) in R.items():s=s.replace(ORD+old+'L',ORD+new+'L').replace(r[1:]+":'"+old+"'",r[1:]+":'"+new+"'")
    writeif(p,s)
 summary=d/'checks/population.csv'
 if summary.exists():
    pop=list(csv.DictReader(summary.open()))
    for a in pop:
        if a['ref'] in ('CN1','CN2'):a.update(value=M,footprint=F,native_mpn_field=M)
        if a['ref'] in R:a['value']=R[a['ref']][1]+' 0.1%'
    with summary.open('w',newline='') as f:w=csv.DictWriter(f,pop[0],lineterminator='\n');w.writeheader();w.writerows(pop)
 p=m/'selections.csv';rows=list(csv.DictReader(p.open()))
 for a in rows:
    if a['ref'] in ('CN1','CN2'):a.update(cad_value=M,footprint=F,manufacturer=fields['Manufacturer'],mpn=M,basis='Raspberry Pi CM5 section 4.1.1 and Amphenol drawing 10164227 sheet 4',lcsc='C7435219',needs='HOLD: GS-12-1404 E has no six-positive grouped-current approval at 2.5 A or more.')
    if a['ref'] in R:
        _,v,__,code,lcsc=R[a['ref']];a.update(cad_value=v+' 0.1%',mpn=ORD+code+'L',lcsc=lcsc)
 with p.open('w',newline='') as f:w=csv.DictWriter(f,rows[0],lineterminator='\n');w.writeheader();w.writerows(rows)

if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('checkout',nargs='?',type=Path,default=Path(__file__).resolve().parents[3]);a=p.parse_args();apply(a.checkout)
