#!/usr/bin/env python3
"""In the destination project only, install process land variants after process_close.

Never copy a placed footprint into a library to make DRC green. Load the
configured source masters, apply just the reviewed pad edits, save in a new
project-local library, and update exactly the three placed-symbol assignments.
No source library, symbol pin, property apart from Footprint, or model is edited.
"""
import os,sys
from pathlib import Path
import pcbnew as k
from sexpr import load,save,kids,kid,prop,val,q
from process_lands import REFS,edit_lands

NAME='TidyProcess'
def install(pcb):
    pcb=pcb.resolve();d=pcb.parent;lib=d/(NAME+'.pretty');table=d/'fp-lib-table';rows=load(table);maps={val(kid(x,'name')[1]):val(kid(x,'uri')[1]) for x in kids(rows,'lib')};assert NAME not in maps
    b=k.LoadBoard(str(pcb));assert any(g.GetName()=='Process-reviewed integrated escapes' for g in b.Groups());sch={p:load(p) for p in d.glob('*.kicad_sch')};changes={};jobs=[]
    for ref in REFS:
        f=b.FindFootprintByReference(ref);original=f.GetFPIDAsString();nickname,name=original.split(':',1);src=os.path.expandvars(maps[nickname].replace('${KIPRJMOD}',str(d)));master=k.FootprintLoad(src,name);assert master,(src,name);edit_lands(ref,master)
        matches=[(path,s) for path,body in sch.items() for s in kids(body,'symbol') if val(prop(s,'Reference')[2])==ref];assert len(matches)==1,(ref,matches);path,s=matches[0];field=prop(s,'Footprint');assert val(field[2])==original
        new=NAME+':'+name;field[2]=q(new);changes[path]=sch[path];master.SetFPIDAsString(new);f.SetFPIDAsString(new);jobs.append(master)
    assert not lib.exists();lib.mkdir();io=k.PCB_IO_KICAD_SEXPR()
    for master in jobs:io.FootprintSave(str(lib),master)
    rows.append(['lib',['name',q(NAME)],['type',q('KiCad')],['uri',q('${KIPRJMOD}/'+lib.name)],['options','""'],['descr',q('JLC06161H-3313 reviewed lands; J611 mechanical pitch on HOLD')]])
    save(table,rows)
    for p,body in changes.items():save(p,body)
    assert k.SaveBoard(str(pcb),b,True)

if __name__=='__main__':install(Path(sys.argv[1]))
