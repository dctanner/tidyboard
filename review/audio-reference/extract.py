#!/usr/bin/env python3
"""Read only: checksum and summarize pinned Eagle CAD; JSON on stdout. Stdlib only.
No downloads/exports written to a checkout or /tmp. Coordinates mm, Eagle +Y up.
"""
import argparse
import hashlib
import io
import json
import math
from pathlib import Path
import urllib.request
import xml.etree.ElementTree as ET
import zipfile

MANIFEST = json.loads(Path(__file__).with_name('sources.json').read_text())


def checked(data, digest):
    actual = hashlib.sha256(data).hexdigest()
    if actual != digest:
        raise ValueError(f'checksum mismatch: expected {digest}, got {actual}')
    return data


def download(url):
    with urllib.request.urlopen(url, timeout=60) as r:
        data = r.read(32_000_001)
        if len(data) > 32_000_000:
            raise ValueError('archive too large')
    return data


def read_xml(s, local):
    result = {}
    if not local and 'commit' in s:
        repo = s['repo'].removeprefix('https://github.com/')
        archive = download(f'https://codeload.github.com/{repo}/zip/{s["commit"]}')
    for ext in ['brd', 'sch']:
        name = f'{s["basename"]}.{ext}'
        if local:
            data = (local / s['local_dir'] / name).read_bytes()
        else:
            if 'commit' not in s:
                kind = {'brd': 'pcb', 'sch': 'sch'}[ext]
                archive = checked(download(s['url_prefix'] + kind.upper() + '.zip'), s[kind+'_zip_sha256'])
            with zipfile.ZipFile(io.BytesIO(archive)) as z:
                member, = [p for p in z.namelist() if p.split('/')[-1] == name]
                data = z.read(member)
        result[ext] = ET.fromstring(checked(data, s[ext]))
    return result['brd'].find('drawing/board'), result['sch'].find('drawing/schematic')


def point(e, *keys):
    return tuple(float(e.get(k)) for k in keys)


def transform(e, x, y):
    rot = e.get('rot', 'R0'); a = math.radians(float(rot.split('R')[-1]))
    # Rotations used by the measured functional-pad sets are unmirrored.
    if 'M' in rot:
        raise ValueError('unsupported mirrored functional-pad placement')
    return (float(e.get('x')) + x*math.cos(a) - y*math.sin(a),
            float(e.get('y')) + x*math.sin(a) + y*math.cos(a))


def sizes(pts):
    xs, ys = zip(*pts)
    return [round(max(xs)-min(xs), 4), round(max(ys)-min(ys), 4)]


def length(w):
    x1,y1,x2,y2 = point(w,'x1','y1','x2','y2'); c = math.radians(abs(float(w.get('curve',0))))
    return math.hypot(x2-x1, y2-y1) * (c/(2*math.sin(c/2)) if c else 1)


def analyze(s, local):
    b, sch = read_xml(s, local)
    elements = {e.get('name'):e for e in b.findall('elements/element')}
    packages = {(lib.get('name'), p.get('name')):p for lib in b.findall('libraries/library') for p in lib.findall('packages/package')}
    parts = {p.get('name'):p for p in sch.findall('parts/part')}
    devices = {(lib.get('name'),ds.get('name'),dev.get('name')):dev for lib in sch.findall('libraries/library') for ds in lib.findall('devicesets/deviceset') for dev in ds.findall('devices/device')}
    nets = {}; pads = {}
    for sig in b.findall('signals/signal'):
        n = sig.get('name'); refs = []
        for c in sig.findall('contactref'):
            key = (c.get('element'),c.get('pad')); pads[key] = n; refs.append('.'.join(key))
        wires = [w for w in sig.findall('wire') if w.get('layer') in ['1','16']]
        nets[n] = {'pads':refs,'cu_wire_sum_mm':round(sum(map(length,wires)),3),
                   'widths_mm':sorted({float(w.get('width')) for w in wires}), 'layers':sorted({w.get('layer') for w in wires}),
                   'via_drills_mm':[float(v.get('drill')) for v in sig.findall('via')],
                   'pours':len(sig.findall('polygon'))}
    pins = {}
    for net in sch.findall('sheets/sheet/nets/net'):
        for pin in net.findall('segment/pinref'):
            ref = pin.get('part'); name = pin.get('pin')
            if ref not in s['focus']: continue
            dev = devices[tuple(parts[ref].get(x) for x in ('library','deviceset','device'))]
            conn, = [c for c in dev.findall('connects/connect') if c.get('pin')==name and c.get('gate')==pin.get('gate')]
            for pad in conn.get('pad').split():
                if pads[ref,pad] != net.get('name'):
                    raise ValueError(f'SCH/BRD differ: {ref} {name} {pad}')
                pins[f'{ref}.{pad}'] = [name,pads[ref,pad]]
    pts = []; holes = {}; functional = s['functional_pads']
    for ref in functional:
        e = elements[ref]; pkg = packages[e.get('library'),e.get('package')]
        for p in list(pkg.findall('smd')) + list(pkg.findall('pad')):
            if p.tag == 'pad':
                # Envelope of explicit donor pad; only round/octagonal are used here.
                x,y = transform(e,*point(p,'x','y')); d=float(p.attrib['diameter'])/2
                pts.extend([(x-d,y-d),(x+d,y+d)])
                holes[ref+'.'+p.get('name')] = [round(x,4),round(y,4),float(p.get('drill')),2*d]
            else:
                dx,dy = point(p,'dx','dy')
                for i in [-0.5,0.5]:
                    for j in [-0.5,0.5]:pts.append(transform(e,*transform(p,i*dx,j*dy)))
    # For these three convex outlines only: quarter-circle corners with tangents on cardinal axes.
    outline = [point(w,*xy) for w in b.findall('plain/wire[@layer="20"]') for xy in [('x1','y1'),('x2','y2')]]
    rules = {p.get('name'):p.get('value') for p in b.findall('designrules/param') if p.get('name') in ('layerSetup','msDrill','msWidth','mdWireWire','mdWirePad')}
    return {'outline_centerline_mm':sizes(outline),'rules':rules, 'focus_mapped_pins':pins, 'functional_pad_bbox_mm':sizes(pts) if pts else None,
            'functional_pth_xy_drill_od_mm':holes,'net_metrics':nets, 'placements':{ref:[e.get(k) for k in ('value','package','x','y')]+[e.get('rot','R0')] for ref,e in elements.items() if any((ref,p.get('name')) in pads for p in packages[e.get('library'),e.get('package')].iter() if p.tag in ('smd','pad'))}}


if __name__ == '__main__':
    ap = argparse.ArgumentParser(description=__doc__); g = ap.add_mutually_exclusive_group(required=True)
    g.add_argument('--local',type=Path,help='parent of unmodified donor dirs (see sources.json)'); g.add_argument('--download',action='store_true',help='read archives in memory only')
    opt = ap.parse_args(); print(json.dumps({k:analyze(s,opt.local) for k,s in MANIFEST.items()},sort_keys=True,indent=2))
