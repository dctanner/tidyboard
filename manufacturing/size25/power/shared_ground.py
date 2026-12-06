"""Superpose the coupled pack input and servo current on the ENTIRE host-return plane, at the same time as both loaded VBUS/VCONN, PCIe, fan and CM5. U500.3 negative and U500.4 positive are the point of regulation. Both normal 2A motor and 3A 1s pulses; never de-rate a host to pass. Include dedicated legacy 5A-CM5 stress (not the operating allocation or socket rating)."""
import sys,json,gzip,os,itertools,math
from pathlib import Path
sys.path.append(str(Path(__file__).resolve().parents[3]/'hardware/guard/tools'));import pack_contract as pc
mode,src,out=sys.argv[1:4];base={'J611','J530','U500','U530','U22','U12','CN1','CN2','J102','J101','U11'};extra={'R921','U510','Q202','J800','TP901'}
if mode=='export':
 import host_copper as hc;hc.export(src,out,terminal_refs=base|extra);sys.exit(0)
import shapely as s,host_fem as h
area=float(sys.argv[4]);d=json.load(gzip.open(src));orig=h.triangle.triangulate;h.triangle.triangulate=lambda inputs,opts:orig(inputs,opts+'q8');K,p=h.assemble(d,area);rows=[]
for name,m,distributed in [('host_only',0,True),('normal',pc.IMOTOR,True),('pulse',pc.IPULSE,True),('5A_CM5_pulse_stress_not_rating',pc.IPULSE,False)]:
 G=[('J800.1','U510.9',m),('R921.2','U510.9',pc.BLEED),('U510.9','Q202.3',pc.branch12(m)),('U500.3','Q202.3',pc.branch5()),('TP901.1','Q202.3',pc.BIAS)]
 if name=='host_only':G=[] # No pack-return assistance credit toward conservative VBUS requirement.
 for ori in itertools.product(range(2),repeat=2):
  try:r=h.solve(K,p,d,80,ori,4.96,50,.9,distributed,G,contact_stats=True)
  except Exception as e:r={'orient':ori,'refusal':repr(e)}
  rows.append({'mode':name,'motor_A':m,'extra_ground_pairs':G,**r});print(name,ori,r.get('J530_V'),r.get('J611_V'),r.get('refusal'),flush=True)
Path(out).write_text(json.dumps({'board_sha256':d['sha256'],'mm2':area,'stack':d['stack'],'roi_mm':d['roi_mm'],'barrel_mm':float(os.environ.get('FEM_BARREL_MM','.018')),'node_count':int(K.shape[0]),'model':'simultaneous pack return, servo return, complete USB+fan+PCIe+CM5 8.50A rail; 4.96V source, 80C, copper 90%, 50mOhm each USB terminal, 90mOhm each CM5 terminal shared by the solve. Separate 5A-CM5 stress replaces fan/PCIe allocated loads to keep 8.50A, never an operating rating. No transistor switching transient, physical measurement, thermal or contact qualification.','rows':rows},indent=1)+'\n')
