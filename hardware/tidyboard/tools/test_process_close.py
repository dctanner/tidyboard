#!/usr/bin/env python3
"""Regression against the actual saved *input* and two different placements.
Usage: test_process_close.py dir/34775f0/tidyboard.kicad_pcb (sibling DRU required).
Tests process geometry only. Always run project parity and CAM separately.
"""
import contextlib,io,shutil,sys,tempfile
from pathlib import Path
import pcbnew as k
from process_close import apply,MARK,key
from process_redundant import covered,spur

def run(src):
    with tempfile.TemporaryDirectory(dir='/var/tmp',prefix='process-regression-') as tmp:
        d=Path(tmp);B=k.LoadBoard(str(src));offset=k.VECTOR2I(3750000,-2150000)
        # Translate entire connected geometry without altering local topology.
        for t in [*B.GetFootprints(),*B.GetTracks(),*B.Zones(),*B.GetDrawings()]:t.Move(offset)
        p=d/'translated.kicad_pcb';k.SaveBoard(str(p),B,True);shutil.copy(src.with_suffix('.kicad_dru'),p.with_suffix('.kicad_dru'))
        outs=[]
        for i,base in enumerate([src,src,p]):
            out=d/str(i)/'tidyboard.kicad_pcb'
            with contextlib.redirect_stdout(io.StringIO()):apply(base,out)
            outs.append(out)
        assert outs[0].read_bytes()==outs[1].read_bytes()
        dru=outs[0].with_suffix('.kicad_dru').read_text();assert dru.startswith(src.with_suffix('.kicad_dru').read_text()) and dru.count(MARK)==1
        A=k.LoadBoard(str(outs[0]));C=k.LoadBoard(str(outs[2]));ta={key(t):t for t in A.GetTracks()};tc={key(t):t for t in C.GetTracks()};assert ta.keys()==tc.keys()
        for u,t in ta.items():
            q=tc[u];assert t.GetStart()+offset==q.GetStart() and t.GetEnd()+offset==q.GetEnd(),u
        for ref,pad in [('J611','B3'),('J611','4'),('SW3','4'),('J530','A12')]:
            a=A.FindFootprintByReference(ref).FindPadByNumber(pad);c=C.FindFootprintByReference(ref).FindPadByNumber(pad);assert a.GetPosition()+offset==c.GetPosition() and a.GetSize()==c.GetSize()
        base=k.LoadBoard(str(src));tt={key(t):t for t in base.GetTracks()};candidates=[*A.GetTracks(),*A.GetPads()];clock=tt['faa2904b-8f4e-42be-92d0-bc0d944e57cb'];assert covered(clock,candidates);clock.Move(k.VECTOR2I(500000,0));assert not covered(clock,candidates)
        stub=tt['0786d264-a6e8-4e77-92f0-7d2b6f33a82b'];assert spur(stub,list(ta.values()));stub.SetStart(stub.GetStart()+k.VECTOR2I(100000,0));assert not spur(stub,list(ta.values()))
        bad=d/'bad.kicad_pcb';bad.write_text(src.read_text().replace('(thickness 0.035)','(thickness 0.070)',1));
        try:apply(bad,d/'badout.kicad_pcb')
        except ValueError:pass
        else:raise AssertionError('accepted different foil')
        print('PASS byte-repeatability, translated placement UUID/local geometry, conservative copper coverage / spur negative controls and wrong-stack rejection')
if __name__=='__main__':run(Path(sys.argv[1]))
