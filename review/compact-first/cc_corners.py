"""Adjust the existing fixed-current on-state FEM rows for independent feedback divider initial tolerances.
Not a new switching/temperature/dropout/aging/fault simulation. Do not count 250 mA as J611 service.
"""
import gzip, json
from pathlib import Path
D=Path(__file__).resolve().parent

def bounds(ref, rt, rb, tr, fb_tol):
    return (ref*(1-fb_tol)*(1+rt*(1-tr)/(rb*(1+tr))),
            ref*(1+fb_tol)*(1+rt*(1+tr)/(rb*(1-tr))))

def result():
    # Nominal refs and fitted divider tolerances from U500 TPSM843A22 & U508 TPSM81033 schematics/BOM.
    main=bounds(.500,13.7,1.50,.0005,.01)
    boost=bounds(.600,78.7,10.,.001,.015)
    dx=(main[0]-5.0666667*.99,main[1]-5.0666667*1.01)
    dc=(boost[0]-5.322*.985,boost[1]-5.322*1.015)
    meshes={}
    for mesh in ('.075','.15'):
        with gzip.open(D/'evidence'/('power-host'+mesh+'.json.gz'),'rt') as f:data=json.load(f)
        assert data['native_sha256']=='a030a796d22d725a753e8d736835364ce33e733934027571928822a8cbc4aacd'
        rows=data['rows']; cases={}
        for a in (.200,.211,.250):
            rr=[r for r in rows if r['loaded'] and r['CM5_A']==2.95 and r['VCONN1_A']==a];assert len(rr)==12
            low={k:round(min(r['contact_volts_lo'][k] for r in rr)+(dc[0] if k=='cc611' else dx[0]),6) for k in rr[0]['contact_volts_lo']}
            high={k:round(max(r['contact_volts_hi'][k] for r in rr)+(dc[1] if k=='cc611' else dx[1]),6) for k in low}
            cases[str(a)]=dict(west_CC_A=a,lower_on_state_V=low,upper_on_state_V=high,below_west_min_disconnect=a<.225,conditional_loaded_lower_screen=a<.225 and min(low.values())>=4.75)
        assert not cases['0.25']['conditional_loaded_lower_screen'] and all(cases[str(a)]['conditional_loaded_lower_screen'] for a in (.20,.211))
        meshes[mesh]=cases
    return dict(main_static_V=list(main),boost_static_V=list(boost),mesh=meshes,note='On-state source sensitivity only; original ripple deductions retained. 0.225 A is TI minimum J611 disconnect threshold; 0.250 A is trip-possible stress, not qualified continuous cable power. No release.')
if __name__=='__main__':print(json.dumps(result(),indent=2))
