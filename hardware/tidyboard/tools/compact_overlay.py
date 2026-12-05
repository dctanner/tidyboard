"""Exact replay of the KiCad-validated low-speed overlay joins. KiCad's native
unordered connected-item iterator can choose a different existing via between
processes. Bind the reviewed terminal escapes to the source *before* the
repair, rather than picking an arbitrary member. Never copy fills or netcodes.
Run this file PRE_OVERLAY_PCB FILLED_PCB to emit an updated review candidate.
"""
import hashlib,json,sys
from pathlib import Path
import pcbnew as k
from clearance import layers
artifact=Path(__file__).with_name('compact-overlay.json')
def rec(t):
 return [t.m_Uuid.AsString(),t.GetNetname(), 'via' if isinstance(t,k.PCB_VIA) else 'arc' if isinstance(t,k.PCB_ARC) else 'line',t.GetLayer(),list(t.GetStart()),list(t.GetEnd()),t.GetWidth(k.F_Cu) if isinstance(t,k.PCB_VIA) else t.GetWidth(),t.GetDrillValue() if isinstance(t,k.PCB_VIA) else list(t.GetMid()) if isinstance(t,k.PCB_ARC) else 0]
def key(b):
 tracks=sorted(rec(t) for t in b.GetTracks());pads=sorted([p.m_Uuid.AsString(),p.GetNetname(),list(p.GetPosition()),list(p.GetSize()),list(p.GetDrillSize()),p.GetOrientationDegrees(),list(p.GetLayerSet().Seq())] for p in b.GetPads());return hashlib.sha256(json.dumps([tracks,pads],separators=(',',':')).encode()).hexdigest()
def replay(b,ix):
 data=json.loads(artifact.read_text());assert key(b)==data['before_sha256'],'Input geometry changed. Re-route/review terminal control joins, re-run DRC, native and plotted-net audits before rebinding.'
 for uid,n,kind,l,a,c,w,h in data['items']:
    assert n in ('VBUS_EN','SS_MODE','SS_VBUS_GATE','SS_ATT_N','+3V3','GND'),n
    if kind=='via':
        t=k.PCB_VIA(b);t.SetViaType(k.VIATYPE_THROUGH);t.SetPosition(k.VECTOR2I(*a));t.SetDrill(h);t.SetWidth(w)
    else:
        assert kind=='line';t=k.PCB_TRACK(b);t.SetStart(k.VECTOR2I(*a));t.SetEnd(k.VECTOR2I(*c));t.SetWidth(w);t.SetLayer(l)
    t.SetUuid(k.KIID(uid));t.SetNetCode(b.FindNet(n).GetNetCode());b.Add(t);ix.insert(t)
if __name__=='__main__':
 before,after=[k.LoadBoard(x) for x in sys.argv[1:]];initial={t.m_Uuid.AsString() for t in before.GetTracks()};print(json.dumps(dict(before_sha256=key(before),items=sorted(rec(t) for t in after.GetTracks() if t.m_Uuid.AsString() not in initial)),indent=2))
