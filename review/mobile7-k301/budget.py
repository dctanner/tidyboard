"""Static terminal/contact/coil sensitivities, never a transfer-time guarantee or relay interrupt rating."""
import json,math,itertools
from pathlib import Path
D=Path(__file__).resolve().parent
if not __debug__: raise SystemExit('assertions required')
out={}; full=12.6*1.007
for key,file,Rw,Rs in [('retained',D.parent/'k301-relay/proof/hot-before-.15.json',360,82),('G6RN_trial',D/'proof/hot10.15.json',655,160)]:
    m=json.loads(file.read_text()); assert m['copper_C']==80 and m['barrel_mm']=='.018' and m['foil_factor']==.90
    x,y,z=[t['hot_mOhm'] for t in m['legs']];d=out[key]={'board':m['board'],'legs_mOhm':[x,y,z],'coil_corners':{},'copper_contact_sensitivity':{}}
    nom=15/(Rw+Rs); d['nominal_23C']=[nom,nom*Rw,nom**2*Rw,nom**2*Rs]
    for temp in [-40,23,85,105]:
        corners=[]
        for vs,er,ew in itertools.product((14.25,15.75),(.99,1.01),(.9,1.1)):
            rw=Rw*ew*(1+.00393*(temp-23));rs=Rs*er;i=vs/(rs+rw)
            corners.append((i,i*rw,i*i*rw,i*i*rs))
        d['coil_corners'][temp]={k:[min(s),max(s)] for k,s in zip(['I_A','Vcoil_V','Pcoil_W','Pballast_W'],zip(*corners))}
    # At 23 C, highest possible divider loss at pickup; lowest possible input corresponding to initial must-release voltage. Not a hot time bound.
    d['pickup_23C_adapter_max']=8.4*(1+Rs*1.01/(Rw*.9));d['release_23C_adapter_below']=1.2*(1+Rs*.99/(Rw*1.1));d['Rshorted_coil_Wmax']=15.75**2/(Rs*.99)
    for contact in [0,3,10,30,100]:
        c=d['copper_contact_sensitivity'][contact]={}
        for label,i,r in [('RUN_7A',7,x+y),('RUN_8A',8,x+y),('CHG_2p4A',2.4,x+z),('CHG_0p2022A',.2022,x+z)]:c[label]={'mV':i*(r+contact),'W_local':i*i*(r+contact)/1000,'W_contact':i*i*contact/1000}
out['envelope']={'valid_9s_base_if_1s_at_8':math.sqrt((10*7**2-8**2)/9),'invalid_7_plus_8_RMS':math.sqrt(.9*49+.1*64),'old_9_plus_11_RMS':math.sqrt(85),'I2_steady_ratio':7**2/9**2,'I2_hot_peak_ratio':8**2/11**2,'I2_10s_ratio':49/85,'Vbat_normal_corner':full,'C115_116_energy_J_if_fully_unequal_at_28p43uF':.5*28.43e-6*full**2}
# No physical fault impedance/curve; do not replace unknowns with service limit or parse null as a rating.
out['fault']={'pack_Rloop_min':None,'HF1_total_clearing':None,'K301_fault_break_A':None,'declared_safe':False}
print(json.dumps(out,indent=2))
