"""Offline acceptance of the rejected, exact native project patch and constrained evidence. Does not release hardware."""
import gzip,hashlib,json,os,shutil,subprocess,sys,tempfile
from pathlib import Path
D=Path(__file__).resolve().parent; R=D.parents[1]; P=D/'proof';sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
if not __debug__:raise SystemExit('assertions required')
a=json.loads((P/'check.json').read_text());assert a['release'] is False and a['stack_Cu']==6 and a['opens_parity']==[0,0] and a['DRC_saved_refill']==[0,0] and a['film_islands']==321 and a['numbered_pins']==1054 and a['process_issues']==0
control=json.loads((P/'control.json').read_text());assert control['board_sha256']==a['source_board'] and control['actual_plot_hashes_rechecked'] and control['named_islands']==321 and control['release'] is False
pdir=Path('hardware/size25-six');board=pdir/'tidyboard.kicad_pcb'; assert sha(R/board)==a['source_board'];diff=gzip.decompress((P/'native.patch.gz').read_bytes())
with tempfile.TemporaryDirectory(dir=os.environ.get('TMPDIR','/var/tmp')) as temp:
    w=Path(temp);(w/pdir).mkdir(parents=True)
    for f in ('tidyboard.kicad_pcb','battery.kicad_sch','fp-lib-table','sym-lib-table'):shutil.copy(R/pdir/f,w/pdir/f)
    subprocess.run(['git','apply','--whitespace=nowarn','-'],cwd=w,input=diff,check=True)
    assert sha(w/board)==a['board'] and sha(w/pdir/'RelayMobile.pretty/G6RN-1.kicad_mod')==sha(D/'RelayMobile.pretty/G6RN-1.kicad_mod')
    assert subprocess.run(['git','apply','--check','-'],cwd=w,input=diff,stderr=subprocess.DEVNULL).returncode!=0 # no double application
j=json.loads(subprocess.check_output([sys.executable,'-B',str(D/'budget.py')])); assert j==json.loads((P/'budget.json').read_text());e=j['envelope'];assert 6.87<e['valid_9s_base_if_1s_at_8']<6.89 and e['invalid_7_plus_8_RMS']>7
ar=json.loads((P/'area10.json').read_text());assert ar['board']==[a['source_board'],a['board']] and 35.89<ar['transfer_mm2'][0]-ar['transfer_mm2'][1]<35.90 and ar['top']['net_clear_delta_mm2']==ar['through']['net_clear_delta_mm2']==ar['outline_gain_mm2']==0
hot=[json.loads((P/f'hot10{m}.json').read_text()) for m in ('.15','.30')];assert all(t['board']==a['board'] for t in hot);assert all(abs(x['hot_mOhm']/y['hot_mOhm']-1)<.015 for x,y in zip(hot[0]['legs'],hot[1]['legs']))
print('PASS exact native patch (including replay refusal), board identities, mobile RMS/peak budget, paired-mesh bounds, area/film receipts. Engineering only.')
if '--release' in sys.argv:raise SystemExit('REFUSED: no variant release; service bounds do not qualify wetting, withstand or a fault interruption.')
