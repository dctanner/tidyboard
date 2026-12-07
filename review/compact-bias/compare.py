"""Apply one service policy to fresh signed-FEM solves. Divergent physical regulator topologies keep their own source models. Never mix board/plot identities."""
import hashlib,itertools,json,math,sys
from pathlib import Path
import pcbnew as k
W,H=map(Path,sys.argv[1:3]);R=Path(__file__).resolve().parents[2]
J=lambda p: json.loads(p.read_bytes());sha=lambda p: hashlib.sha256(p.read_bytes()).hexdigest()
projects={'base':'size25-six','bay':'compact-first-bay','inc':'compact-first-bay-increment','power':'compact-power','hybrid':'compact-hybrid','selected':'compact-bias'}
shas=['fc8a07c5','495d08ae','c7f99743','a030a796','e6ccc1ae','3c86722b'];out={};prod=set(itertools.product(itertools.product(range(2),repeat=2),['run','host','pulse']))

def rpath(board):
    names=['SYS_SENSE_P','SYS_SENSE_N','SYS_FB','SS_BOOST_FB'];res={n:.1 for n in names}
    for t in board.GetTracks():
        n=t.GetNetname()
        if n not in res:continue
        rho=.01724*(1+.00393*80)/1000
        if isinstance(t,k.PCB_VIA):res[n]+=rho*1.60/(math.pi*t.GetDrillValue()/1e6*.018*.9)
        else:res[n]+=rho*t.GetLength()/1e6/((.035 if t.GetLayer() in (k.F_Cu,k.B_Cu) else .0152)*.9*t.GetWidth()/1e6)
    return res

def ends(top,bottom,tol,tcr):
    e=100*tcr*1e-6
    return [(top/bottom)*(1+s*tol)*(1+s*e)/((1-s*tol)*(1-s*e)) for s in (-1,1)]

for (name,project),prefix in zip(projects.items(),shas):
    B=(H if name=='hybrid' else R)/'hardware'/project/'tidyboard.kicad_pcb';native=sha(B);assert native.startswith(prefix);b=k.LoadBoard(str(B));sels=name=='selected';remote=name in ('hybrid','power');paths=rpath(b) if remote else {};meshes={};d=W/'common'/name
    for den in ('.075','.15'):
        f=J(W/'promoted/hot1'/(den+'.json') if sels else d/('hot'+den+'.json'));assert f['native_sha256']==native and f['Cu_C']==80 and f['min_foil']==.9 and f['barrel_mm']==.018 and len(f['rows'])==216
        cases={};scans=[]
        for r in f['rows']:
            low=dict(r['contact_volts_lo']);high=dict(r['contact_volts_hi']); assert r['kcl_A']<2e-5
            if remote:
                # Actual fitted resistors. Use opposite 25 ppm/K x 100 K, independent over/under initial errors, qualification-only 100nA FB and hot sense lead errors.
                rt=13.8 if name=='hybrid' else 13.7; gr=ends(rt,1.5,.0005,25);ga=ends(78.7,10,.001,25);v=r['feedback_node_deltas_V'];I=.505/(1500*(1-.0005)*(1-.0025));ip=I+1e-7+abs(v['pos_local_minus_remote'])/(47*.99*.99);im=I+.000095+abs(v['neg_local_minus_remote'])/(47*.99*.99)
                ep=ip*(paths['SYS_SENSE_P']+.10);en=im*(paths['SYS_SENSE_N']+.10)
                # L1 upper bound, includes possible divider-bottom to GOSNS offset and shared length on FB; do not assume all such errors cancel.
                me=ep+(1+gr[1])*en+(1+gr[1])*(I+1e-7)*paths['SYS_FB']+1e-7*rt*1000*1.0005*1.0025+.001
                ae=abs(v['boost_out_minus_upper_R'])+ga[1]*abs(v['boost_GND_minus_lower_R'])+30e-9*78700*1.001*1.0025+.00007*(1+ga[1])*paths['SS_BOOST_FB']+.001
                for sg,i,pp,mv,av in [(-1,0,low,.495,.6*.958),(1,1,high,.505,.609)]:
                    dm=mv*(1+gr[i])+sg*(.011+me)-(5.0666667*(1+sg*.01)+sg*.011);da=av*(1+ga[i])+sg*(.025+ae)-(5.322*(1+sg*.015)+sg*.025)
                    for key in pp: pp[key]+=da if key=='cc611' else dm
            scans.append((r,low,high))
        for cc in (.2,.211,.25):
            rr=[q for q in scans if q[0]['loaded'] and q[0]['CM5_A']==2.95 and q[0]['VCONN1_A']==cc];assert len(rr)==12 and {(tuple(q[0]['flips']),q[0]['mode'])for q in rr}==prod and all(abs(q[0]['rail_A']-8.5)<.0001 for q in rr)
            low={n:min(q[1][n] for q in rr)for n in rr[0][1]};high={n:max(q[2][n] for q in rr)for n in low};cases[str(cc)]={'lower_V':low,'upper_V':high,'service_screen':cc<.225 and min(low.values())>=4.75,'forced_trip_possible':cc>=.225}
        meshes[den]={'cases':cases,'idle_high':{n:max(q[2][n] for q in scans if not q[0]['loaded'] and q[0]['CM5_A']==0 and q[0]['mode']=='host') for n in low},'max_kcl_A':max(q[0]['kcl_A'] for q in scans)}
    feeds={}
    for den in ('.15','.30'):
        f=J(W/'promoted/feed1'/(den+'.json') if sels else d/('feed'+den+'.json'));assert f['board_sha256']==native and all('refusal' not in r and r['max_residual_A']<2e-5 for c in f['case'].values() for r in c);feeds[den]={n:sum(r['sheet_loss_W'] for r in rr)for n,rr in f['case'].items()}
    assert all(mesh['cases']['0.211']['service_screen']==sels and mesh['cases']['0.2']['service_screen']==sels and not mesh['cases']['0.25']['service_screen'] for mesh in meshes.values());out[name]={'project':project,'physical_sha256':native,'source':'A22 remote & cable-only U22' if remote else 'OKR 4.96/5.23 V conditional; both controller inputs boosted' if sels else 'OKR 4.96/5.23 V conditional; no boost','hot_Cu_C':80,'meshes_mm2':meshes,'feed_W_by_mesh_mm2':feeds}
print(json.dumps(out,indent=2))
