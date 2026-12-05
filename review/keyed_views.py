"""Create native module-absent underside view and top-coordinate overlay with source geometry.
Run under KiCad env; argv[1] is private scratch dir IN checkout. Only render copy loses module model.
"""
import os,sys,subprocess,html
from pathlib import Path
import pcbnew as k
R=Path(__file__).resolve().parent;D=R.parent/'hardware/tidyboard';p=D/'tidyboard.kicad_pcb';b=k.LoadBoard(str(p));work=Path(sys.argv[1]).resolve();work.mkdir(exist_ok=True,parents=True);out=R/'keyed';out.mkdir(exist_ok=True)
fs={f.GetReference():f for f in b.GetFootprints()};m=fs['MODULE1'];assert len(m.Models())==1;m.Models().clear();(work/'mechanical').symlink_to(D/'mechanical') if not (work/'mechanical').exists() else None
view=work/'module-out.kicad_pcb';k.SaveBoard(str(view),b,True)
env=dict(os.environ,KICAD10_3DMODEL_DIR='/usr/share/kicad/3dmodels',KICAD_CONFIG_HOME=str(work/'cfg'));cfg=work/'cfg/10.0/colors';cfg.mkdir(parents=True,exist_ok=True);(cfg/'user.json').write_text('{"meta":{"name":"user","version":6}}')
subprocess.run(['bwrap','--bind','/','/','--ro-bind',str(Path(env['KICAD_PATH']).parents[1])+'/lib/x86_64-linux-gnu/kicad/plugins/3d','/usr/lib/x86_64-linux-gnu/kicad/plugins/3d','kicad-cli','pcb','render','--width','1450','--height','1100','--quality','high','--side','bottom','--zoom','1.0','--background','opaque','-o',str(out/'module-removed.png'),str(view)],check=True,env=env)
# Registered plan projection, looking from the component/USB side. All tracks projected;
# inner intersections in this graphic do NOT imply contact. Gray=other copper. Red dashed=donor only.
svg=['<svg xmlns="http://www.w3.org/2000/svg" width="1200" height="1030" viewBox="0 0 216 185"><rect width="216" height="185" fill="white"/><style>text{font-family:sans-serif;fill:#18232a}</style>'];deftext=lambda x,y,t,s:svg.append(f'<text x="{x}" y="{y}" font-size="{s}">{html.escape(t)}</text>');deftext(3,6,'Keyed ECO • actual artwork & interface locations',4);deftext(3,10,'PCB component-side projection (underside features not mirrored); numbered circles keyed at right.',2.4);svg.append('<g transform="translate(-110,-51)">')
o=k.SHAPE_POLY_SET();assert b.GetBoardPolygonOutlines(o,False);ch=o.Outline(0);svg.append('<polygon fill="#e0eee9" stroke="#233" stroke-width=".3" points="'+' '.join(f'{ch.CPoint(i).x/1e6},{ch.CPoint(i).y/1e6}' for i in range(ch.PointCount()))+'"/>')
for t in b.GetTracks():
 if isinstance(t,k.PCB_VIA):continue
 n=t.GetNetname();color='#1767a6' if n.startswith(('HDMI0','USB3','PCIE','PCIe')) else '#a2b6af';p1=t.GetStart();p2=t.GetEnd();svg.append(f'<path d="M {p1.x/1e6:.3f} {p1.y/1e6:.3f} L {p2.x/1e6:.3f} {p2.y/1e6:.3f}" stroke="{color}" stroke-width=".11"/>')
for f in fs.values():
 if f.GetReference()=='MODULE1':continue
 bb=f.GetBoundingBox(False,False);svg.append(f'<rect x="{bb.GetLeft()/1e6:.3f}" y="{bb.GetTop()/1e6:.3f}" width="{bb.GetWidth()/1e6:.3f}" height="{bb.GetHeight()/1e6:.3f}" fill="none" stroke="#81918b" stroke-width=".13"/>')
orig=k.LoadBoard(str(R.parent/'vendor/argo-v2/KiCad/argo-v2.kicad_pcb'));assert orig.FindFootprintByReference('CN1').GetPosition()==fs['CN1'].GetPosition();items=[('J102','SH fan / 5 V'),('J103','GH I2C / 3V3 • re-keyed'),('J610','USB-C service / isolated VBUS'),('J530','USB-C HS host'),('J611','USB-C SS host • GCT reland'),('HDMI1','retained micro HDMI0'),('CN1','CM5 underside socket'),('CN2','CM5 underside socket'),('J101','PCIe flex • moved 0.70 mm'),('J104','Lite SD • retained'),('J105','SPI wire header'),('J401','isolated 15 V charger input'),('J202','3S cell taps'),('J203','separate charger/BMS probes'),('J201','XT60 pack • revised tools'),('SW900','ARM (not e-stop)'),('J800','12 V servo data/power'),('DPHY1','deleted donor FPC • no copper'),('DPHY2','deleted donor FPC • no copper')]
for i,(r,descr) in enumerate(items,1):
 f=fs.get(r) or orig.FindFootprintByReference(r);x=f.GetX()/1e6;y=f.GetY()/1e6;color='#ac3128' if r.startswith('DPHY') else '#264e77';
 if r.startswith('DPHY'):
  bb=f.GetBoundingBox(False,False);svg.append(f'<rect x="{bb.GetLeft()/1e6}" y="{bb.GetTop()/1e6}" width="{bb.GetWidth()/1e6}" height="{bb.GetHeight()/1e6}" fill="none" stroke="{color}" stroke-width=".3" stroke-dasharray=".75 .5"/>')
 svg.append(f'<circle cx="{x}" cy="{y}" r="2.05" fill="{color}"/><text x="{x}" y="{y+.78}" text-anchor="middle" style="fill:white;font-size:2.2px">{i}</text>')
svg.append('</g>');
for i,(r,desc) in enumerate(items,1):deftext(155,16+7.1*i,f'{i}. {r}',2.25);deftext(155,19+7.1*i,desc,2.00)
deftext(3,173,'Blue: HDMI0 / PCIe / USB3 net centerlines (arcs shown as chords); gray: other nets. Not an impedance or connectivity test.',2.4);deftext(3,178,'Red dashed: historical MIPI flex sockets at registered donor locations, NOT fitted. CM5 and both hosts retained.',2.4);svg.append('</svg>');(out/'artwork-map.svg').write_text('\n'.join(svg))
