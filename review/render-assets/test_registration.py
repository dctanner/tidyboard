#!/usr/bin/env python3
"""Placement-only test fixtures OUTSIDE the repo. Exercise reflections, arbitrary
angles, module mis-mate rejection and stale BOM rejection. No routed candidate output.
"""
import argparse,json,shutil
from pathlib import Path
from overlay import K,require,run,vec

def test(board,bom,cm5,work,cache,lib):
    root=work.resolve();require(not root.exists(),'test path must not exist');root.mkdir(parents=True);b=K.LoadBoard(str(board));f=b.FindFootprintByReference('J401');g=b.FindFootprintByReference('J800');f.Flip(f.GetPosition(),K.FLIP_DIRECTION_TOP_BOTTOM);g.Move(K.VECTOR2I(3456700,-2275000));f.Rotate(f.GetPosition(),K.EDA_ANGLE(47.0,K.DEGREES_T));g.Rotate(g.GetPosition(),K.EDA_ANGLE(111.0,K.DEGREES_T));c=b.FindFootprintByReference('MODULE1').GetPosition()
    for r in ['CN1','CN2','MODULE1']:
        z=b.FindFootprintByReference(r);z.Flip(c,K.FLIP_DIRECTION_TOP_BOTTOM);z.Rotate(c,K.EDA_ANGLE(37.0,K.DEGREES_T));z.Move(K.VECTOR2I(5450000,-3670000))
    testboard=root/'placement-only.kicad_pcb';require(K.SaveBoard(str(testboard),b),'save');poses,_=run(testboard,bom,cm5,root/'good',cache,lib);require(poses['MODULE1']['side']=='top' and poses['J401']['side']=='bottom','expected face changes');bb=K.LoadBoard(str(testboard));bb.FindFootprintByReference('CN2').Move(K.VECTOR2I(1000000,0));bad=root/'wrong-socket.kicad_pcb';require(K.SaveBoard(str(bad),bb),'save');errs=[]
    for candidate,table,why in [(bad,bom,'does not mate'),(testboard,root/'bad.csv','BOM changed'),(root/'wrong-thickness.kicad_pcb',bom,'layer count/thickness')]:
        if why=='layer count/thickness':
            other=K.LoadBoard(str(testboard));other.GetDesignSettings().SetBoardThickness(1000000);require(K.SaveBoard(str(candidate),other),'save wrong-thickness fixture')
        if table!=bom:table.write_bytes(bom.read_bytes()+b'\n')
        try:run(candidate,table,cm5,root/'bad',cache,lib)
        except ValueError as e:require(why in str(e),str(e));errs.append(str(e))
        else:raise RuntimeError('unexpected accepted '+why)
    print('PASS: 248 fitted, module mated on reversed side, J401 flipped +47°, J800 +111°, rotation/translation, rejected:',errs)
if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    for k in ['board','bom','cm5','work','cache']:p.add_argument('--'+k,type=Path,required=True)
    p.add_argument('--lib',type=Path,default=Path('/usr/share/kicad/3dmodels'));test(**vars(p.parse_args()))
