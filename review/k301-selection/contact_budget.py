"""Union of solved local sheet drops with *illustrative* contact slopes. Never a hot rating.
Independent contact conditions are in README; do not infer a temperature or verified charge termination.
"""
import json
from pathlib import Path

if not __debug__: raise SystemExit('refuse optimized Python')
P=Path(__file__).resolve().parent.parent/'k301-relay/proof'
printable={}
for label,file,cases,Rw,Rs in [('retained_Omron','before',(0,10,30,100),360,82),('quarantined_TE','after',(0,3,10,30),254,68)]:
    d=json.loads((P/f'hot-{file}-.15.json').read_bytes())
    assert d['copper_C']==80 and d['foil_factor']==.90 and float(d['barrel_mm'])==.018
    com,run,ch=d['legs']; assert [leg['net'] for leg in d['legs']]==['/battery/HARNESS_FUSED_POS','/battery/RUN','/battery/CHARGE_BAT']
    x,y,z=[leg['hot_mOhm'] for leg in d['legs']]; assert com['stress'][-1]['current_A']==-2.4
    coil=15/(Rs+Rw)
    entry=printable[label]=dict(board=d['board'],coil_nominal_15V_23C={'I_A':coil,'coil_V':coil*Rw,'coil_W':coil**2*Rw,'ballast_W':coil**2*Rs},illustrations=[])
    for contact in cases:
        row={'contact_mOhm':contact}; entry['illustrations'].append(row)
        for key,i,r in [('run_9A',9,x+y),('run_11A',11,x+y),('charge_2p4A',2.4,x+z)]:
            row[key]=dict(positive_path_mV=i*(r+contact),positive_path_W=i*i*(r+contact)/1000,contact_only_W=i*i*contact/1000)
        row['NC_contact_cycle_average_W']=(.9*9**2+.1*11**2)*contact/1000
print(json.dumps(printable,indent=2))
