#!/usr/bin/env python3
"""Disposable geometry-only test; no electrical design, not an alternative board."""
import json, os, tempfile
from pathlib import Path
import pcbnew as k
from mating import check,DATUM

spec=json.loads(Path(__file__).with_name('placement.example.json').read_text())
vec=lambda x,y:k.VECTOR2I(k.FromMM(x),k.FromMM(y))
b=k.BOARD(); loop=[(10,10),(70,10),(70,55),(10,55),(10,10)]
for a,z in zip(loop,loop[1:]):
    edge=k.PCB_SHAPE(b);edge.SetShape(k.SHAPE_T_SEGMENT);edge.SetStart(vec(*a));edge.SetEnd(vec(*z));edge.SetLayer(k.Edge_Cuts);edge.SetWidth(k.FromMM(.05));b.Add(edge)
for port,(x,y,degrees) in zip(spec['ports'],[(25,51.325,0),(49,51.325,0),(26.35,33.6,90)]):
    lib,name=DATUM[port['datum']][0].split(':');libpath=Path(os.environ['KICAD10_FOOTPRINT_DIR'])/(lib+'.pretty');fp=k.FootprintLoad(str(libpath),name);fp.SetFPID(k.LIB_ID(lib,name));fp.SetReference(port['ref']);fp.SetPosition(vec(x,y));fp.SetOrientationDegrees(degrees);b.Add(fp)
with tempfile.TemporaryDirectory(dir=os.environ.get('TMPDIR','/var/tmp')) as td:
    path=Path(td)/'geometry-fixture.kicad_pcb';k.SaveBoard(str(path),b);result=check(path,spec);assert not result['problems'],result
    assert result['ports'][2]['mouth_mm']==[10.0,30.0] and result['ports'][2]['outward']==[-1.0,0.0],result
    spec['obstacle_polygons_mm']={'panel':[(20,56),(32,56),(32,58),(20,58)]};assert 'J530: approach/grip obstructed by external:panel' in check(path,spec)['problems']
    del spec['obstacle_polygons_mm'];b.FindFootprintByReference('J540').SetPosition(vec(39,51.325));k.SaveBoard(str(path),b);assert any('not serviceable while' in p for p in check(path,spec)['problems'])
print('PASS: 3 clear ports including rotated XT60; rejects panel obstruction and neighbor plug/grip conflict.')
