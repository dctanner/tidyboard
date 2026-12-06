"""Join exact-revision native, films/drills, BOM, OCC, port/pack FEM & view receipts.
Run *after* the four fresh CAM, electrical and private assembly checks (REPLAY.md).
Write only public scalar reports. No CAD proxy or approval inferred by this join.
"""
import collections, csv, gzip, hashlib, json, math, sys
from pathlib import Path
from xml.etree import ElementTree as ET
import pcbnew as k

D = Path(__file__).resolve().parent
R = D.parents[1]
W = Path(sys.argv[1]).resolve()
T = Path(sys.argv[2]).resolve(); T.mkdir(exist_ok=True,parents=True)
H = lambda p: hashlib.sha256(p.read_bytes()).hexdigest()
J = lambda p: json.loads(gzip.decompress(p.read_bytes()) if p.suffix=='.gz' else p.read_bytes())
V = J(W/'fitted/views.json'); study = J(R/'review/compact-route/native/comparison.json')
projects = {'base':'size25-six','bay':'compact-first-bay','inc':'compact-first-bay-increment','power':'compact-power'}
summary = {}
for tag,project in projects.items():
    name = 'bay-increment' if tag=='inc' else tag
    power = tag=='power'; c=W/('new-'+tag); bdir=R/'hardware'/project; src=bdir/'tidyboard.kicad_pcb'
    sha=H(src); reg=J(c/'register.json'); comp=J(c/'partitions.json'); fit=J(c/'fit.json'); panel,=J(c/'panel.json'); assert sha==reg['board_sha256']==panel['sha256'] and len(reg['stack']['layers'])==6
    films={p.name:H(p) for p in (c/'films').iterdir()};assert reg['films_sha256']==comp['film_sha256']==films and len(films)==16  # 13 artwork + 2 Excellons + Gerber job
    for mode in ('saved','refill'):
        dr=J(c/(mode+'.json')); assert dr['kicad_version']=='10.0.8' and not any(dr[k] for k in ('violations','unconnected_items','schematic_parity'))
    erc=collections.Counter(row['severity'] for sheet in J(c/'erc.json')['sheets'] for row in sheet['violations']); assert erc=={'warning':41}
    expected={(x['assembled_ref'],x['pad']):x['assembled_pcb_net'] for x in csv.DictReader((c/'expected.csv').open())};xml=ET.parse(c/'pins.xml');ex={(p.get('ref'),p.get('pin')):(n.get('name').replace('/','{slash}') if n.get('name').startswith('unconnected-(') else n.get('name')) for n in xml.findall('./nets/net') for p in n.findall('node')};assert expected==ex
    b=k.LoadBoard(str(src));b.BuildConnectivity();conn=b.GetConnectivity();pads={};nets=collections.defaultdict(set); reps={}
    for p in b.GetPads():
        if p.GetNumber():
            n=p.GetNetname();key=(p.GetParentFootprint().GetReference(),p.GetNumber());assert expected[key]==n;pads[key]=n;nets[n].add(p.m_Uuid.AsString());reps[n]=p
    assert pads==ex and not comp['padless_or_mislabelled_routes'];physical={}
    for n,p in reps.items(): assert nets[n]=={q.m_Uuid.AsString() for q in conn.GetConnectedItems(p) if q.GetClass()=='PAD' and q.GetNumber()}
    for island in comp['components']:
        n,=island['labels']; assert n not in physical; physical[n]={tuple(i) for i in island['pins']}
    assert {pin:n for n,pins in physical.items() for pin in pins}==expected and len(expected)==(1113 if power else 1054) and len(physical)==(333 if power else 321)
    feat=J(c/'features.json');pr=J(c/'process.json');assert not feat['issues'] and not fit['objections'] and pr['board_sha256']==sha and sum(reg['drills'].values())==feat['registered_drills']==pr['registered_drills']; mismatch=pr['mismatches']; assert len(mismatch)==(54 if power else 0) and all(z['in_plotted_land'] and not z['filled'] and not z['capped'] for z in mismatch)
    # Check identities & all four CAM/BOM joins, not just row count.
    bom=W/('bom-'+tag)/'bom-per-ref.csv'; expected_bom=R/('review/compact-power/data/bom-per-ref.csv' if power else 'review/harness-fuse/bom/bom-per-ref.csv');assert H(bom)==H(expected_bom)==V['boards'][name]['bom_sha256']; rows={r['ref']:r for r in csv.DictReader(bom.open()) if r['population']=='fit'}; mpns={r['candidate_mpn'] for r in rows.values()};assert len(rows)==(262 if power else 246)
    if power:
        solids=J(R/'review/compact-power/data/solid.json'); bb=solids['boxes'];assert not solids['changed_overlap_AABB'] and not solids['positive_changed_common_mm3'];step=solids['step_sha256'];stored_sha=solids['native_sha256']
    else:
        solids=J(R/'review/compact-route/native'/name/'solid-fit.json.gz');bb=solids['occurrence_boxes_xyz_y_up_mm'];assert not solids['boolean_failures'] and len(solids['positive_common_volumes'])==2 and all(r['mating_interfaces'] for r in solids['positive_common_volumes']);step=solids['native_assembly_sha256'];stored_sha=solids['board_sha256']
    assert bb.keys()==rows.keys()|{'MODULE1'} and sha==stored_sha==V['boards'][name]['board_sha256'] and V['boards'][name]['step_sha256']==step
    x,y,X,Y=reg['outline']['bounds_mm'];x=min(x,*[l[0] for l,h in bb.values()]);X=max(X,*[h[0] for l,h in bb.values()]);y=min(y,*[-h[1] for l,h in bb.values()]);Y=max(Y,*[-l[1] for l,h in bb.values()]);z=min(0,*[l[2]for l,h in bb.values()]);Z=max(1.6,*[h[2]for l,h in bb.values()]);nominal=[X-x,Y-y,Z-z]
    # Replace lateral grip margin with the supported boot width; keep axial mated allocation, NOT arbitrary cable bends. Z of actual mating plugs not specified.
    plug=[];grip=[]
    for q in fit['paths'].values():
        if 'polygon' not in q: continue
        ring=q['polygon']; grip+=ring; ratio=q['width']/q['grip_total_width']
        for a,e in ((ring[0],ring[1]),(ring[2],ring[3])):
            for sign in (-1,1):plug.append([(i+j+sign*ratio*(i-j))/2 for i,j in zip(a,e)])
    def ext(p):return [max(X,*[i for i,j in p])-min(x,*[i for i,j in p]),max(Y,*[j for i,j in p])-min(y,*[j for i,j in p])]
    ends=[bb[r][1][2]+q['straight_stroke_mm'] if q['axis']=='+Z' else bb[r][0][2]-q['straight_stroke_mm'] for r,q in fit['vertical_harness_review'].items()]+[bb['J105'][1][2]+fit['paths']['J105']['approach_mm']];service=[*ext(grip),max(Z,*ends)-min(z,*ends)]
    reference=study['base' if power else name];assert all(abs(i-j)<.002 for i,j in zip(nominal+service,reference['fitted_and_pose']+reference['service_box']))
    # Two independent mesh densities with identical currents and contact assignments on all geometries.
    fine,coarse=(J(W/(tag+'-host'+a+'.json')) for a in ('.075','.15'));assert fine['native_sha256']==coarse['native_sha256']==sha; rr=fine['rows']; assert len(rr)==len(coarse['rows'])==216 and max(r['kcl_A'] for r in rr)<.00002
    def rowkey(r):return (r['mode'],tuple(r['flips']),r['CM5_A'],r['VCONN1_A'],r['loaded'])
    assert [rowkey(r) for r in rr]==[rowkey(r) for r in coarse['rows']];mesh=max(abs(r['contact_volts_lo'][k]-s['contact_volts_lo'][k]) for r,s in zip(rr,coarse['rows']) for k in r['contact_volts_lo']); contacts={}
    for cc in (.2,.211,.25):
        case=[r for r in rr if r['CM5_A']==2.95 and r['VCONN1_A']==cc and r['loaded']];assert len(case)==12 and all(abs(r['rail_A']-8.5)<.0001 for r in case);contacts[str(cc)]={k:min(r['contact_volts_lo'][k]for r in case) for k in case[0]['contact_volts_lo']}
    peak={k:max(r['contact_volts_hi'][k] for r in rr) for k in rr[0]['contact_volts_hi']};feed={}
    for a in ('.15','.30'):
        f=J(W/(tag+'-feed'+a+'.json'));assert sha==f['board_sha256'] and len(f['case'])==7;assert all(r['max_residual_A']<.00002 for case in f['case'].values() for r in case);feed[a]={mode:sum(r['sheet_loss_W'] for r in rr) for mode,rr in f['case'].items()}
    heat=J(W/(tag+'-heat.json'));assert heat['sha256']==sha
    # Preserve raw electrical rows and exact failing hole coordinates. Raw films/images stay private.
    for stem in ('host.075','host.15','feed.15','feed.30'):
        raw=(W/(tag+'-'+stem+'.json')).read_bytes();(T/(tag+'-'+stem+'.json.gz')).write_bytes(gzip.compress(raw,mtime=0))
    if power:(T/'power-process.json').write_bytes((c/'process.json').read_bytes())
    summary[tag]=dict(board=str(src.relative_to(R)),sha256=sha,native_checks=dict(saved=0,refill=0,opens=0,parity=0,erc=dict(erc),ids=len(expected),named_islands=len(physical),drills=reg['drills'],in_land_process_mismatch=len(mismatch),process_issues=feat['issues'],registered_films=films),bare_wh_mm=panel['actual_box_mm'],native_dielectric_mm2=panel['actual_area_mm2'],arc_dielectric_mm2=reg['outline']['exact_CAM_arc_integral_mm2'],mounted_xyz_mm=nominal,supported_straight_boot_xy_mm=ext(plug),service_xyz_mm=service,panels=[{'panel':p['panel_mm'],'up':p['achieved'],'cell_area':p['mm2_per_unit_repeated_cell']}for p in panel['panels'] if p['method']=='best-grid-or-180deg-pair'],fitted=len(rows),mpns=len(mpns),bom_sha256=H(bom),assembly_step_sha256=step,pack_feed_W_by_mesh=feed,contact_min_V_by_west_CC_A=contacts,contact_max_V_including_idle=peak,max_mesh_drift_V=mesh,max_positive_CM5_contact_A=max(r['cm5_max_positive_A'] for r in rr if r['CM5_A']==2.95 and r['loaded']),assigned_mounted_face_mm2={r:v['mounted_face_mm2'] for r,v in heat['parts'].items()},fitted_view_count=len(V['boards'][name]['views']))
(T/'comparison.json').write_text(json.dumps(dict(active='base',qualification=False,cases=summary),indent=2)+'\n')
