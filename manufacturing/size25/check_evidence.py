"""Offline regression on the published engineering snapshots; NOT substitutable for fresh candidate CAM."""
import collections,csv,json,sys
from pathlib import Path
from fabstack import recipe,require
D=Path(__file__).resolve().parent;E=D/'evidence';read=lambda p:json.loads(p.read_text());base='02330efa21136f02870e7faeba9f40fe3d5c5bf420d3c9717f33f4469f8579d7';six='e3333f2c8eabbab71fd5b42eb5067a9a6de6ed4590333b410428251abb696f7e';other='22c0cf5e03ed24d48bb6e887b7a0ad3a405d50d69b1d46ef820d92cc1e6a60bb'
for n in (6,8):name,a=recipe(n);require(len(a)==2*n-1,name)
r=read(E/'register.json');g=read(E/'gate.json');require(r['board_sha256']==g['board_sha256']==base and r['films_sha256']==g['registered_plot_set'] and g['pure_named_islands']==322 and g['numbered_identities']==1056 and g['copper_layers']==6 and g['size_eligible_8L']==False and g['erc_warning_identities']==41,'baseline register')
m=read(E/'smoke8.json');require(m['nonproduct_diagnostic'] and len(m['stack']['layers'])==8 and len(m['negative_controls'])>=7 and m['negative_controls']['open-on-nonempty-L7-physical-partition']=='Plotted artwork connectivity screen failed','smoke did not reject severed L7')
w=read(E/'smoke8-power.json');require(w['nonproduct'] and w['port_source_layers']==[0,7] and w['deleted_L6_or_L7']=='open' and 0<w['all_eight_sheets_connected_Ohm']<1,'eight-layer DC geometry smoke')
a=read(E/'six-e333-cam.json');p=a['partitions'];require(a['board_sha256']==six and p['named_components']==322 and p['pin_identities']==1056 and 'g3:+5V' in p['extra_named_copper_not_on_its_net'] and a['fresh_refill']=={'unconnected':0,'parity':0,'violation_types':{}},'e333 disposition')
b=read(E/'functional-22c0-cam.json');require(b['board_sha256']==other and b['stack']['name']=='JLC08161H-3313' and set(b['layer_report'])=={'gtl','g1','g2','g3','g4','g5','g6','gbl'} and b['fresh_refill']['unconnected'] and b['cam_refusal'] and b['size_eligible_8L'],'functional trial')
for sha,file in [(base,D/'baseline-fitted.json'),(six,E/'six-e333-fitted.json')]:
    fit=read(file);require(fit['board_sha256']==sha and fit['fitted_containment_screen_pass'] and [d['actual_grid_count'] for d in fit['achieved_panel_grids']]==[4,12,24] and all(len(d['positions_degrees_lower_left_mm'])==d['actual_grid_count'] for d in fit['achieved_panel_grids']),'fitted panels')
for sha,file in [(base,'exact95-18um.json'),(six,'six-e333-18um.json')]:
    result=read(E/file);require(result['board_sha256']==sha and result['barrel_assumption_mm']==.018 and result['ports_.075']['host_only']['J611_V']>=4.75 and result['ports_.075']['host_only']['VCONN1_V']<4.75 and result['pack_branch_only_W_.15']['run_1s']>result['pack_branch_only_W_.15']['run_steady'] and not result['release'],'matched power')
require(len(list(csv.DictReader((E/'sections8.csv').open())))==24,'field cross-sections');print('Verified exact95 and e333 matched panels/18um hot model, eight selected stack + true 8-layer fixture, functional partial failure; engineering only.')
if '--release' in sys.argv:sys.exit('RELEASE REFUSED: real VCONN/source, contact, hot loop/thermal/SI/safety/assembly and vendor evidence needed.')
