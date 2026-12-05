"""Integration regression, including a translated and quarter-turned source group.
Run with KiCad 10 pcbnew and Shapely; writes only to an explicitly given scratch dir.
"""
import argparse,collections,gzip,json,os,shutil,subprocess,uuid
from pathlib import Path
import pcbnew as k
from fit_audit import audit_pcie,vendor_display,D,ROOT
from fit_close import apply,vector
from fit_paths import screen

def run(*args):subprocess.run(list(map(str,args)),check=True)
def geo(b):
    def sig(t):return (t.GetNetname(),t.GetLayer(),tuple(t.GetStart()),tuple(t.GetEnd()),tuple(t.GetMid()) if isinstance(t,k.PCB_ARC) else None)
    return {t.m_Uuid.AsString():sig(t) for t in b.GetTracks()}
def rotate(b):
    org=vector(147,99);v=vector(51,-67);a=k.EDA_ANGLE(90,k.DEGREES_T)
    for i in [*b.GetFootprints(),*b.GetDrawings(),*b.GetTracks(),*b.Zones()]:i.Rotate(org,a);i.Move(v)
def models(b):return sum(any((D/m.m_Filename.replace('${KIPRJMOD}/','').replace('${KICAD10_3DMODEL_DIR}',os.environ['KICAD10_3DMODEL_DIR'])).exists() for m in f.Models()) for f in b.GetFootprints())

def main():
    ap=argparse.ArgumentParser(description=__doc__);ap.add_argument('out',type=Path);ap.add_argument('--cam-python',type=Path);ap.add_argument('--cm5-bounds',type=Path);args=ap.parse_args();od=args.out.resolve();od.mkdir();p=D/'tidyboard.kicad_pcb';dst=od/p.name
    for ext in ('kicad_dru','kicad_pro'):shutil.copy(p.with_suffix('.'+ext),od)
    shutil.copytree(D/'mechanical',od/'mechanical');b=k.LoadBoard(str(p));a=k.LoadBoard(str(p));before=geo(b);old_m=models(b);apply(b);b.BuildConnectivity();k.ZONE_FILLER(b).Fill(b.Zones());assert k.SaveBoard(str(dst),b);changes={u for u,x in geo(b).items() if before.get(u)!=x};assert len(changes)>133
    run('kicad-cli','pcb','drc','--format','json','-o',od/'drc.json',dst);rep=json.loads((od/'drc.json').read_text());forbidden={'courtyards_overlap','shorting_items','solder_mask_bridge'};assert not rep['unconnected_items']
    # If a refilled parent still has unrelated legacy violations do not conceal them. Validate these changes only.
    key=lambda v:(v['type'],v['description'],tuple(sorted(x['uuid'] for x in v['items'])))
    baseline={key(v) for v in json.loads(gzip.decompress((D/'checks/drc.json.gz').read_bytes()))['violations']}
    for v in rep['violations']:
        assert v['type'] not in forbidden,v
        if v['type'] in ('clearance','hole_to_hole','hole_clearance') and changes.intersection(x['uuid'] for x in v['items']):assert key(v) in baseline,v
    audited=audit_pcie(k.LoadBoard(str(D.parent/'carrier/carrier.kicad_pcb')),b);assert len(audited)==133
    vdir=ROOT/'vendor/argo-v2/KiCad';run('kicad-cli','sch','export','netlist','--format','kicadxml','-o',od/'vendor.xml',vdir/'argo-v2.kicad_sch');hdmi=vendor_display(k.LoadBoard(str(vdir/'argo-v2.kicad_pcb')),b,od/'vendor.xml')
    paths=screen(b,json.loads(args.cm5_bounds.read_text()) if args.cm5_bounds else None);(od/'paths.json').write_text(json.dumps(paths,indent=2)+'\n');assert not paths['objections'],paths['objections'];new_m=models(b)
    if args.cam_python:
        cam=od/'cam';cam.mkdir();run('kicad-cli','pcb','export','gerbers','--check-zones','-l','F.Cu,In1.Cu,In2.Cu,In3.Cu,In4.Cu,B.Cu','-o',cam,dst);run('kicad-cli','pcb','export','drill','--excellon-separate-th','-o',cam,dst);env=dict(os.environ);env.pop('PYTHONPATH',None)
        subprocess.run([str(args.cam_python),str(D/'tools/cam_audit.py'),str(cam),str(D/'checks/all-pins.csv')],check=True,env=env)
    rotate(a);apply(a);rotate(b);A=geo(a);B=geo(b);assert A.keys()==B.keys()
    for u in changes:assert A[u]==B[u],(u,A[u],B[u])
    for f in a.GetFootprints():assert b.FindFootprintByReference(f.GetReference()).GetPosition()==f.GetPosition(),f.GetReference()
    print(json.dumps(dict(overlaps=0,opens=0,shorts=0,explicitly_audited_pcie=133,models_before=old_m,models_after=new_m,hdmi_nets=len(hdmi),objections=paths['objections'],quarter_turn='pass',other_drc_counts=collections.Counter(v['type'] for v in rep['violations'])),indent=2))
if __name__=='__main__':main()
