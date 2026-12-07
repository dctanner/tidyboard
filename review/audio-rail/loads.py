"""Design ceilings in mA, NOT part maximums. No peripheral current inferred from pin continuity.
Each (supply pad, return pad) entry consumes one current; C charging uses the actual cap terminals.
"""
# Fixed incumbent population; GPIO bank consumes current at VREF, not at a mythical third source.
INC=[('U22.8','U22.31',2),('U23.8','U23.7',2),('U23.5','U23.6',1),('U24.5','U24.3',1.5),('U24.6','U24.3',.5),('U7.5','U7.2',.5),('U16.5','U16.3',.5),('U800.5','U800.3',.5),('U801.5','U801.3',.5),('U14.1','CM-',3.6),('LED1.1','U16.3',3.6),('R12.1','CM-',.30),('R46.2','U22.31',.02),('R53.2','U23.7',.36),('R800.1','CM-',.08),('R915.1','CM-',.36),('CN1.39','J105.9',8)]
# DC bias incl local bypass leakage; buffer/mic running allowances exceed sleep; divider uses both 820R resistors.
AUX=[('U1000.16','U1000.8',.15),('U1005.4','U1005.2',6),('U1003.1','U1003.2',.25),('R1008.1','R1009.2',1.58)]
# Direct +3V3, local 2V5, original board including SD switch OUT cap. Nominal uF; charge at +20% below.
CAP={'C1000':.1,'C1003':.1,'C1004':10,'C1007':2.2,'C1010':.1,'C1001':.1,'C1002':1,'C1008':2.2,'C1009':.1,'C601':.1,'C77':.1,'C78':.1,'C81':.1,'C800':.1,'C801':.1,'C30':10}
LOCAL={'C1001','C1002','C1008','C1009'}; REV={'C77','C78','C81','C30'}
MODES=('control','legacy-idle','audio-idle','capture','play-average','play-peak','ramp','legacy-ramp','overlap','challenge')
VRMS=.35; COIL=6.48; AMP_FLOOR=2.90; EFF=.75

def loads(mode,side=0):
 if mode=='control':return [] # untouched original 5V/CC receipt (no explicit 3V3 circulation)
 assert mode in MODES
 leg=mode.startswith('legacy'); play=mode.startswith('play') or mode in ('overlap','challenge'); active=mode=='capture' or play;amp=('U1002.'+('7','8')[side],'U1002.'+('3','11')[side]);x=INC+AUX+[
  ('J105.10',('J105.5','J105.9')[side],100 if leg else 0),('J103.2','J103.1',50 if leg else 0),
  ('R1000.1','R1001.2',0 if leg else .36),('U1001.5','U1001.3',1 if active else .1),('U1004.5','U1004.2',1 if active else .15),
  ('CN1.39','R1002.2',.760),('CN1.39','R1003.2',.760),('CN1.39','R1007.2',.760),('CN1.39','U1004.2',3.00),('CN1.39','R1006.2',4.8),(*amp, (4+1000*VRMS**2/(COIL*EFF*AMP_FLOOR) if mode=='play-average' else 220 if mode=='challenge' else 120 if mode in ('play-peak','overlap') else 4))]
 if mode in ('ramp','legacy-ramp','overlap'):
  # Simultaneous positive charging at every cap up to 2 V/ms; no credit for delayed LDO or card switch.
  for c,uf in CAP.items():
   pos,neg=('2','1') if c in REV else ('1','2'); x.append((c+'.'+pos,c+'.'+neg,1.20*uf*2))
 return x

def admitted(total,amp,*,gpio=18.08,eta=.8):
 # No favorable sharing necessary for the conditional <=.300 A profile. .400 retained for the prior worksheet.
 reflected=(3.465*total+1.89*.100)/(4.75*eta)
 if not (0<=total<=.300 and 0<=amp<=min(total,.120) and 0<=gpio<=50 and .8<=eta<=1 and reflected<=.450):
  raise ValueError('outside conditional contact/amp/GPIO/reflected-input envelope')
 return reflected

if __name__=='__main__':
 import argparse
 p=argparse.ArgumentParser();p.add_argument('--total-A',type=float,required=True);p.add_argument('--amp-A',type=float,required=True);a=p.parse_args();print(f'{admitted(a.total_A,a.amp_A):.6f} A reflected')
