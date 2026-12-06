"""Use unchanged geometric union/checker. Distinguish JST's two isolated MP (same vendor pin designator) by landed X."""
from pathlib import Path
import sys,csv
import cam_audit as audit
from gerbonara.utils import MM
real=audit.read_x2;seen=set()
def ids(path):
 for obj,attrs in real(path):
  if attrs.get('.P',[])[:2] in (['J940','MP'],('J940','MP')):
   assert attrs.get('.N',['N/C'])[0] in ('N/C',''),attrs
   poly=audit.shape(next(iter(obj.to_primitives(MM))));x,y=poly.centroid.coords[0];assert 196<x<209 and -167<y<-159,(x,y)
   pin='MP_L' if x<202.8 else 'MP_R';seen.add(pin);attrs=dict(attrs);attrs['.P']=[attrs['.P'][0],pin,*attrs['.P'][2:]]
  yield obj,attrs
W=Path(sys.argv[1]);a=W/'pins.csv';p=W/'all-land-ids.csv';p.write_text(a.read_text()+'J940,MP_L,mechanical_J940_L\nJ940,MP_R,mechanical_J940_R\n');audit.read_x2=ids;audit.main(W/'films',p,W/'partitions.json');assert seen=={'MP_L','MP_R'}
