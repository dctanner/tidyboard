#!/usr/bin/env python3
"""Postprocess the assembled six-layer PCB, not its individual source projects.

Run once after composition/placement. The input PCB and DRU are never modified.
Supply a new output PCB (copy its siblings for project-aware DRC). Frame changes
are supported for the connector land edits; via siting uses current obstacles.
Recheck native DRC/parity, CAM islands, and plot dimensions on every output.
"""
import argparse
import hashlib
import json
import math
import re
import uuid
from pathlib import Path

import pcbnew as k
from clearance import Index, layers, pt
from process_redundant import covered, spur

HERE = Path(__file__).resolve().parent
MANIFEST = HERE / 'process_scope.json'
NS = uuid.UUID('41d2e967-f671-4722-aa4e-09882996c051')
MARK = '# BEGIN qualified-feature process scope'

def uid(s): return k.KIID(str(uuid.uuid5(NS,s)))
def key(t): return t.m_Uuid.AsString()
def xy(p): return p.x/1e6,p.y/1e6

def verify_stack(p):
    # Match the native stack section, not footprints/graphics with similar names.
    text=p.read_text().split('(stackup',1)[1].split('(copper_finish',1)[0]
    def values(name):return re.findall(r'\('+name+r' ([^\)]+)\)', text)
    d=[float(n) for n in values('thickness')][:13]
    if d != [.01524,.035,.0994,.0152,.55,.0152,.1088,.0152,.55,.0152,.0994,.035,.01524] or values('material')[:5]!=['"3313"','"FR4"','"2116"','"FR4"','"3313"']:raise ValueError('not selected JLC06161H-3313 / 1oz + 0.5oz stack')

def or_(terms): return '('+' || '.join(terms)+')'
def scope(board,tracks,manifest):
    # Only ungrouped objects actually reviewed enter the new group. Existing
    # carrier and USB groups survive unchanged; keep exact HDMI/PCIe width rules.
    group=k.PCB_GROUP(board);group.SetName('Process-reviewed integrated escapes');group.SetUuid(uid('escapes'));board.Add(group)
    for u in manifest['ungrouped']:
        t=tracks.get(u)
        if t and not t.GetParentGroup():group.AddItem(t)
    groups=['USB30-HS','USB31-SS','SERVICE-OTG',group.GetName()]; carrier='Argo retained carrier'
    def member(a,names):return or_([f"{a}.memberOfGroup('{name}')" for name in names])
    def pads(a):return or_([f"{a}.memberOfFootprint('{r}')" for r in manifest['pad_refs']])
    def cu(a):return f"({a}.Type == 'Track' || {a}.Type == 'Arc' || {a}.Type == 'Via')"
    rules=[]
    def add(name,test,constraint):rules.append(f'(rule "3313: {name}"\n    (condition "{test}")\n    (constraint {constraint}))\n')
    add('USB / integrated neck widths', f"{member('A',groups)} && A.Type != 'Via'",'track_width (min 0.10mm)')
    add('reviewed copper spacing', f"{cu('A')} && {cu('B')} && {member('A',groups+[carrier])} && {member('B',groups+[carrier])}",'clearance (min 0.10mm)')
    add('land to reviewed copper',f"A.Type == 'Pad' && {pads('A')} && {cu('B')} && {member('B',groups+[carrier])}",'clearance (min 0.10mm)')
    for what,cons in [('reviewed mechanical via land','via_diameter (min 0.40mm)'),('reviewed mechanical via tool','hole_size (min 0.20mm)'),('reviewed mechanical via annulus','annular_width (min 0.10mm)')]:
        add(what,f"A.Type == 'Via' && {member('A',groups)}",cons)
    # At the *internal locator cuts* only, never at the outer profile. unary edge
    # constraint is evaluated against the copper item with the edge as B.
    for ref,name in [('J610','SERVICE-OTG'),('J611','USB31-SS')]:
        add(ref+' routed locator', f"(A.memberOfGroup('{name}') || A.memberOfFootprint('{ref}')) && B.memberOfFootprint('{ref}')",'edge_clearance (min 0.20mm)')
    add('J611 mechanical hole wall',"A.Type == 'Pad' && B.Type == 'Pad' && A.memberOfFootprint('J611') && B.memberOfFootprint('J611')",'hole_to_hole (min 0.45mm)')
    return MARK+'\n# See PROCESS-CLOSURE.md; only applicable on this exact six-layer stack.\n'+''.join(rules)+'# END qualified-feature process scope\n'

def apply(src,dst):
    verify_stack(src); base=src.with_suffix('.kicad_dru').read_text(); assert MARK not in base
    if dst.exists() or dst.resolve()==src.resolve():raise FileExistsError(dst)
    board=k.LoadBoard(str(src));tracks={key(t):t for t in board.GetTracks()};m=json.loads(MANIFEST.read_text());log=[]
    membership={key(item):g for g in board.Groups() for item in g.GetItems()}
    def remove(u,expected):
        t=tracks[u];assert t.GetNetname()==expected,(u,expected,t.GetNetname());g=membership.get(u)
        if g:g.RemoveItem(t)
        board.Remove(t);t.thisown=False;del tracks[u];log.append(['remove redundant',u,expected])
    # These are stale carrier barrels assigned to USB overlay nets. No incoming
    # trace; the real CTX2_P through transition at bfd8c313 remains untouched.
    remove('07a52849-1a83-42e1-ae28-e3cba7b960fd','CTX2_P');remove('6c5360a5-b76b-4f5e-9704-96208e304c54','SS_CC_HOLD')
    # Stubs from replaced fan/USB interconnects (updated terminal connections retained).
    for u,n in [('d115aae7-77ac-4b0b-8b6a-a0b9f244fabe','GND'),('736ea41a-b4ea-4b2b-a268-e49b83e88b62','+3V3'),('304440ed-1b98-48a5-8331-2051d169b709','VBUS_EN')]:remove(u,n)
    def movevia(u,n,gap):
        t=tracks[u];assert t.GetNetname()==n;p=t.GetPosition();a=xy(p);diam=t.GetWidth(k.F_Cu)/1e6
        connected=[(r,r.GetStart()==p) for r in tracks.values() if r!=t and r.GetNetname()==n and (r.GetStart()==p or r.GetEnd()==p)];assert all(type(r)==k.PCB_TRACK for r,_ in connected)
        ix=Index(board)
        for _,dx,dy in sorted((i*i+j*j,i,j) for i in range(-160,161) for j in range(-160,161) if i or j):
            q=(a[0]+dx*.025,a[1]+dy*.025)
            if any((hx,hy)!=a and math.dist(q,(hx,hy)) < hr+t.GetDrillValue()/2e6+.25 for hx,hy,hr in ix.holes):continue
            if all(ix.clear(n,l,diam,q,q,gap) for l in layers) and all(ix.clear(n,r.GetLayer(),r.GetWidth()/1e6,q,xy(r.GetEnd() if start else r.GetStart()),gap) for r,start in connected):break
        else: raise ValueError(('no safe via site',u))
        for r,start in connected:(r.SetStart if start else r.SetEnd)(pt(q))
        t.SetPosition(pt(q));log.append(['relocate via',u,n,a,q])
    movevia('76e58cff-0ec9-4c23-883c-980d59031783','GND',.2)
    movevia('dbc9d6f2-78a7-457c-be60-0fb71cb8e2bd','GND',.13)
    movevia('8ed711cb-34fb-4880-9d3d-c2eafa57ed4f','+5V',.11)
    def pad(r,n):return board.FindFootprintByReference(r).FindPadByNumber(n)
    # B-row drills are fixed by the connector drawing. Add copper instead of
    # shrinking the holes. The residual drill-wall compatibility is a HARD HOLD.
    for i in range(1,13):
        p=pad('J611','B'+str(i));assert tuple(p.GetDrillSize())==(400000,400000);p.SetSize(pt((.70,.70)))
    p=pad('J611','4');assert tuple(p.GetDrillSize())==(600000,1200000);p.SetSize(pt((.96,1.52)))
    for p in board.FindFootprintByReference('SW3').Pads():
        if p.GetNumber()=='4' and p.GetAttribute()==k.PAD_ATTRIB_PTH:p.SetSize(pt((.72,1.22)))
    # Round only the four duplicate ground land corners closest to the two
    # USB4105 locating holes. Keep nominal 0.60 x 1.15 and the pad centers.
    for s in ['A1','A12','B1','B12']:pad('J530',s).SetRoundRectRadiusRatio(.36)
    for p in board.GetPads():
        if p.GetAttribute()==k.PAD_ATTRIB_NPTH:p.SetLocalClearance(k.FromMM(.205))
    # B3 has a 0.5 um source-grid center error relative to the drawing's
    # 0.8-mm pitch; derive its nominal location from the next two same-row lands.
    p=pad('J611','B3');p.SetPosition((pad('J611','B2').GetPosition()+pad('J611','B5').GetPosition())/2)
    # A direct GND plane connection is physical copper, not a lower spoke count.
    for s in ['1','B1','B12']:pad('J611',s).SetLocalZoneConnection(k.ZONE_CONNECTION_FULL)
    # Pull the 0.60 mm VBUS feed away from the locator on the original arc's
    # inside corner. Chord keeps both endpoints / width; never narrows VBUS.
    u='e0062525-461f-4bb3-ac27-11f37056c1cc';old=tracks[u];assert old.GetNetname()=='H1_VBUS' and isinstance(old,k.PCB_ARC)
    seg=k.PCB_TRACK(board);seg.SetStart(old.GetStart());seg.SetEnd(old.GetEnd());seg.SetWidth(old.GetWidth());seg.SetLayer(old.GetLayer());seg.SetNetCode(old.GetNetCode());seg.SetUuid(uid('chord:'+u));g=membership.get(u);remove(u,'H1_VBUS');board.Add(seg)
    if g:g.AddItem(seg)
    # The old 0.40-mm-wide HDMI auxiliary 5V arc stopped 0.127 mm
    # short of the land center (only its round cap connected). Terminate on
    # the center of the 0.20-mm-wide pin with a matching short neck instead.
    u='8b074c21-d757-4b6d-9c72-154f623d8c1e';old=tracks[u];p=pad('HDMI1','19');assert p.GetNetname()==old.GetNetname()
    seg=k.PCB_TRACK(board);seg.SetStart(old.GetStart());seg.SetEnd(p.GetPosition());seg.SetWidth(k.FromMM(.20));seg.SetLayer(old.GetLayer());seg.SetNetCode(old.GetNetCode());seg.SetUuid(uid('aux5v:'+u));g=membership.get(u);remove(u,p.GetNetname());board.Add(seg)
    if g:g.AddItem(seg)
    # Pure overlap inside a barrel/land is checked against actual geometry, not
    # accepted because of a net name or because connectivity currently passes.
    for u in m['redundant_candidates']:
        t=tracks.get(u)
        if t and (covered(t,[*board.GetPads(),*tracks.values()]) or spur(t,list(tracks.values()))):remove(u,t.GetNetname())
    # VBUS_EN had two branches ending in space, left from the rotated controls.
    # Only touch the reviewed statically identified branch, never bulk-delete
    # every item marked dangling by DRC. Pilot CAM proves the retained net.
    for u in ['3bd3105b-311a-43e0-aef0-6b398884c556']:
        if u in tracks:remove(u,'VBUS_EN')
    rules=scope(board,tracks,m)
    k.ZONE_FILLER(board).Fill(board.Zones());dst.parent.mkdir(parents=True,exist_ok=True);k.SaveBoard(str(dst),board,True);dst.with_suffix('.kicad_dru').write_text(base+'\n'+rules)
    print(json.dumps(log,indent=2));return log

if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__);parser.add_argument('input',type=Path);parser.add_argument('output',type=Path);args=parser.parse_args();apply(args.input,args.output)
