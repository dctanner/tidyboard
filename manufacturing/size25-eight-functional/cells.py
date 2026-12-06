"""Extract rigid placement cells and native courtyard, tail and seated-module constraints from exact95. mm."""
from pathlib import Path
import re,csv,json,hashlib,sys,collections
import pcbnew as k
ROOT=Path(__file__).resolve().parents[2]; S=ROOT/'hardware/exact95/tidyboard.kicad_pcb'; D=Path(__file__).resolve().parent
SHA='02330efa21136f02870e7faeba9f40fe3d5c5bf420d3c9717f33f4469f8579d7'
def group(n,x,y):
 if n in ('J611','J101','J103','J104','J105','CN1','CN2','MODULE1') or n in 'C51 C52 C53 C603 Q601 Q602 R51 R604 R605 TP601 U12 R46 R47 R48 C601 C602 R601 R602 R603 U22'.split():return 'module-north'
 if n in ('HDMI1','SW3','J102','J201','J202','J203','J401','J301','F201','K301','J800','J610','H1','H2','H3','H4'):return n
 j=int(re.search(r'\d+',n)[0]);
 if 100<=j<200:return 'charger-'+('control' if x>=133 else ('input' if y>=169 else 'switch'))
 if 200<=j<300:return 'protect' if x<155 else 'pass-FET'
 if 300<=j<400:return 'relay-drive'
 if 500<=j<510:return 'V5-buck'
 if (510<=j<530 or j in [630,631]):return 'servo-buck'
 if 530<=j<600:return 'SS-launch'
 if 800<=j<900:return 'ADC-NTC' if x<140 else 'servo-monitor'
 if 900<=j<1000:return 'rail-guard' if y<134 else ('servo-guard' if y<160 else ('pack-guard' if x>=135 else 'chg-guard'))
 if n in ('R6','R7'):return 'J610'
 if x<111:return 'service-control'
 return 'module-north'
def xy(p):return tuple(i/1e6 for i in p)
def get():
 assert hashlib.sha256(S.read_bytes()).hexdigest()==SHA;b=k.LoadBoard(str(S));h={r['ref']:float(r['height_mm']) for r in csv.DictReader((ROOT/'review/exact95/models/per-ref.csv').open()) if r['height_mm']};gs=collections.defaultdict(lambda:dict(refs=[],rect=[],edge=None))
 for f in sorted(b.GetFootprints(),key=lambda f:f.GetReference()):
  n=f.GetReference();x,y=xy(f.GetPosition());g=group(n,x,y);e=gs[g];e['refs'].append(n);f.BuildCourtyardCaches();q=f.GetCourtyard(f.GetLayer());bb=q.BBox() if q.OutlineCount() else f.GetBoundingBox(False,False);side=0 if f.GetLayer()==k.F_Cu else 1
  def rect(bb,s): e['rect'].append([s,*xy(bb.GetOrigin()),*xy(bb.GetEnd()),n]);
  if n=='MODULE1': rect(bb,2)
  else:
   rect(bb,side)
   if side==1 and h.get(n,3.5)>3.4 and g!='module-north':rect(bb,2)
   for pad in f.Pads():
    if pad.GetDrillSize().x:
     rect(pad.GetBoundingBox(),1-side)
     if n.startswith('H'):rect(bb,1-side);rect(bb,2)
  if n in ['J611','J610','HDMI1','J201','J530']:
   edge,delta={'J611':(3,100),'J610':(2,95),'HDMI1':(1,200),'J201':(1,200),'J530':(0,190)}[n];e['edge']=[edge,(delta+(-.65 if edge>=2 else .65))];
 for g,e in gs.items():
  rr=e['rect'];ox=round((min(r[1] for r in rr)+max(r[3] for r in rr))/2,2);oy=round((min(r[2] for r in rr)+max(r[4] for r in rr))/2,2);e['origin']=[ox,oy]
 return dict(sorted(gs.items()))
if __name__=='__main__':
 gs=get();Path(sys.argv[1]).write_text(json.dumps(gs,indent=1));print(len(gs));
 for name,e in gs.items():
  x,y=e['origin'];side,delta=e['edge'] or (-1,0);print(name,x,y,side,delta-[x,y][side%2],len(e['rect']));
  for s,a,b,c,d,n in e['rect']:print(s,a-x,b-y,c-x,d-y)
