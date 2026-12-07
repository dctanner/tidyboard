#!/usr/bin/env python3
"""Offline only. No firmware writes, GPIO/ALSA/proc/sys access or module loading."""
from pathlib import Path
import hashlib, json, os, struct, subprocess as sp, sys, tempfile
D=Path(__file__).resolve().parent
W=Path(sys.argv[1]).resolve()
T=Path(os.environ['TMPDIR']).resolve()
if T==Path('/tmp') or Path('/tmp') in T.parents or (D.parents[1] in T.parents):
    sys.exit('Set TMPDIR to a disk-backed directory outside /tmp and Git')
for line in (D/'inputs.sha256').read_text().splitlines():
    h,f=line.split(); assert hashlib.sha256((W/f).read_bytes()).hexdigest()==h,f
modules=['snd-soc-googlevoicehat-codec','snd-soc-rpi-simple-soundcard','designware_i2s']
dep=(W/'modules.dep').read_text(); assert all('/'+m+'.ko.xz:' in dep for m in modules)
base=W/'bcm2712-rpi-cm5-cm5io.dtb'
def read_dtb(f):
    """Node/property dictionary for a semantic diff independent of table ordering."""
    b=f.read_bytes(); magic,_,i,j=struct.unpack_from('>4I',b); assert magic==0xd00dfeed
    stack=[]; nodes={}
    while True:
        token,=struct.unpack_from('>I',b,i); i+=4
        if token==1:
            end=b.index(0,i); stack.append(b[i:end].decode()); i=(end+4)&~3
            path='/'.join(stack) or '/'; nodes[path]={}
        elif token==2: stack.pop(); path='/'.join(stack) or '/'
        elif token==3:
            n,k=struct.unpack_from('>2I',b,i); i+=8
            key=b[j+k:b.index(0,j+k)].decode(); nodes[path][key]=b[i:i+n]; i=(i+n+3)&~3
        elif token==9: return nodes
        else: assert token==4

def string(b): return b.rstrip(b'\0').decode()
def cells(b): return list(struct.unpack('>'+str(len(b)//4)+'I',b))
def sha(f): return hashlib.sha256(f.read_bytes()).hexdigest()

def validate_dma(nodes, prod):
    provider = string(nodes['/__symbols__']['rp1_dma'])
    controller = nodes[provider]
    if (provider != prod.rsplit('/',1)[0]+'/dma@188000' or
            string(controller['compatible']) != 'snps,axi-dma-1.01a' or
            cells(controller['#dma-cells']) != [1]):
        raise ValueError('RP1 DMA controller identity/cell format')
    h, = cells(controller['phandle'])
    names = string(nodes[prod]['dma-names']).split('\0')
    raw = cells(nodes[prod]['dmas'])
    if names != ['tx','rx'] or len(raw) != 4:
        raise ValueError('DMA names/tuple count')
    tx, rx = raw[:2], raw[2:]
    # include/dt-bindings/mfd/rp1.h at pinned Linux SHA, not inferred from DTB.
    if tx[1] == rx[1]:
        raise ValueError('duplicate TX/RX request')
    if tx != [h,0x20] or rx != [h,0x1f]:
        raise ValueError('wrong DMA provider or I2S0 request')
    return {name:dict(provider=provider,phandle=handle,request=req)
            for name,(handle,req) in zip(names,(tx,rx))}

with tempfile.TemporaryDirectory(dir=T) as td:
    o=Path(td)/'tidy-audio.dtbo'; p=Path(td)/'applied.dtb'
    sp.run(['dtc','-@','-I','dts','-O','dtb','-o',o,D/'tidy-audio.dts'],check=True)
    sp.run(['fdtoverlay','-i',base,'-o',p,o],check=True)
    a=read_dtb(base); z=read_dtb(p)
    def sym(s): return string(z['/__symbols__'][s])
    def ph(s): return cells(z[s]['phandle'])[0]
    def is_enabled(path):
        while True:
            if string(z[path].get('status',b'okay')) not in ('ok','okay'): return False
            if path=='/': return True
            path=path.rsplit('/',1)[0] or '/'
    g,prod,cons,sound,pins,sd=map(sym,['rp1_gpio','i2s_clk_producer','i2s_clk_consumer','sound','rp1_i2s0_18_21','tidy_sd17'])
    codec='/voicehat-codec'; assert 'raspberrypi,5-compute-module' in string(z['/']['compatible']).split('\0')
    assert prod==sym('rp1_i2s0') and prod.endswith('/i2s@a0000') and pins.startswith(g+'/')
    assert cells(z[prod]['pinctrl-0'])==[ph(pins)] and string(z[pins]['function'])=='i2s0'
    assert string(z[pins]['pins']).split('\0')==['gpio18','gpio19','gpio20','gpio21']
    dma=validate_dma(z,prod)
    assert is_enabled(dma['tx']['provider'])
    # Actual mutated applied DTBs, not fabricated parser inputs.
    negative=[]; h=dma['tx']['phandle']
    for raw,error in (([h,32,h,32],'duplicate TX/RX request'),
                      ([ph(g),32,h,31],'wrong DMA provider or I2S0 request'),
                      ([h,31,h,32],'wrong DMA provider or I2S0 request')):
        bad=Path(td)/'bad.dtb'; bad.write_bytes(p.read_bytes())
        sp.run(['fdtput','-t','u',bad,prod,'dmas',*map(str,raw)],check=True)
        try: validate_dma(read_dtb(bad),prod)
        except ValueError as e:
            if str(e)!=error: raise
            negative.append(dict(cells=raw,rejected=error))
        else: raise AssertionError('accepted malformed DMA tuples')
    assert string(z[codec]['compatible'])=='tidyboard,ordered-voicehat' and cells(z[codec]['sdmode-gpios'])==[ph(g),17,0]
    assert cells(z[codec]['pinctrl-0'])==[ph(sd)] and string(z[sd]['function'])=='gpio' and string(z[sd]['pins'])=='gpio17' and 'bias-pull-down' in z[sd]
    assert cells(z[sd]['drive-strength'])==[8]
    assert cells(z[codec]['voicehat_sdmode_delay'])==[5] and cells(z[sound]['i2s-controller'])==[ph(prod)] and string(z[sound]['compatible'])=='googlevoicehat,googlevoicehat-soundcard'
    assert all(is_enabled(s) for s in (g,prod,codec,sound)) and not any(is_enabled(s) for s in (cons,sym('spi1')))
    assert set(z)-set(a)=={sd,codec} and not set(a)-set(z)
    changed={s:sorted(k for k in set(a[s])|set(z[s]) if a[s].get(k)!=z[s].get(k)) for s in a if a[s]!=z[s]}
    assert changed=={prod:['status'],sound:['compatible','i2s-controller','status'],'/__symbols__':['tidy_sd17']},changed
    # Default active pinctrl owners for these RP1 pins, including nested groups.
    by_ph={ph(s):s for s in z if 'phandle' in z[s]}; owners={}
    for s,props in z.items():
        if 'pinctrl-0' not in props or not is_enabled(s): continue
        for h in cells(props['pinctrl-0']):
            if h==0: continue
            grp=by_ph[h];
            if not grp.startswith(g+'/'): continue
            for n in z:
                if n!=grp and not n.startswith(grp+'/'): continue
                for pin in string(z[n].get('pins',b'')).split('\0'):
                    if pin in ('gpio17','gpio18','gpio19','gpio20','gpio21'): owners.setdefault(pin,[]).append(s)
    assert owners=={**{f'gpio{i}':[prod] for i in range(18,22)},'gpio17':[codec]},owners
    print(json.dumps(dict(dtc=sp.check_output(['dtc','-v'],text=True).strip(),base_sha256=sha(base),dts_source_sha256=sha(D/'tidy-audio.dts'),overlay_sha256=sha(o),merged_sha256=sha(p),kernel=(W/'git_hash').read_text().strip(),added=sorted(set(z)-set(a)),changed=changed,active_default_pin_owners=owners,dma=dma,dma_negative=negative,vendor_module_index_before_replacement=modules,target='real CM5/CM5IO, static application only'),indent=2))
