"""Protected inspection DSN; no autorouter import. Eight physical foil order, actual PTH spans, all pins, no signal on the two GND reference foils. Keep all source wires/vias protected. Restrict new slow-net proposals to validated foils; HOLD_OTHER cannot be auto-routed safely and requires external selection guard. Polygonized DSN is NOT production artwork."""
import sys,gzip,hashlib,csv,re,json
from pathlib import Path
from cells import k,ROOT
sys.path.insert(0,str(ROOT/'hardware/tidyboard/tools'));from sexpr import parse,kid,kids,dump,val
from crossings import SLOW
from fabstack import native

def run(board,out):
 assert native(board)['name']=='JLC08161H-3313';b=k.LoadBoard(str(board));raw=out.with_suffix('.raw.dsn');assert k.ExportSpecctraDSN(b,str(raw));txt=raw.read_text();assert txt.count('(string_quote ")')==1;doc=parse(txt.replace('(string_quote ")','(string_quote __QUOTE__)'));doc[1]='UNVERIFIED-functional-cell-trial.dsn';s=kid(doc,'structure');net=kid(doc,'network');w=kid(doc,'wiring');ls=kids(s,'layer');names=[val(l[1]) for l in ls];assert names==['Top Layer',*[f'Inner{i}' for i in range(1,7)],'Bottom Layer'];
 for i,l in enumerate(ls):
  assert kid(kid(l,'property'),'index')[1]==str(i)
  if i in (1,6):kid(l,'type')[1]='power'
 for o in w[1:]:assert o[0] in ('wire','via');kid(o,'type')[1]='protect'
 vias=kid(s,'via')[1:];assert all(val(v).startswith('Via[0-7]') for v in vias);via='"Via[0-7]_650:300_um"';assert via in vias
 desired={(r['assembled_ref'],r['pad']):r['assembled_pcb_net'] for r in csv.DictReader((ROOT/'hardware/tidyboard/checks/all-pins.csv').open())};seen={};slow=[];hold=[]
 for n in kids(net,'net'):
  name=val(n[1]);(slow if name in SLOW else hold).append(n[1]);
  for a in kid(n,'pins')[1:]:
   ref,pad=re.sub(r'@\d+$','',val(a)).split('-',1);assert desired[ref,pad]==name,(ref,pad,name);seen[ref,pad]=name
 assert seen==desired and len(slow)+len(hold)==322
 for cl in kids(net,'class'):net.remove(cl)
 net.append(['class','HOLD_OTHER',*hold]);net.append(['class','LF_ONLY',*slow,['circuit',['use_via',via],['use_layer','"Top Layer"','Inner2','Inner3','Inner4','Inner5','"Bottom Layer"']],['rule',['width','200'],['clearance','200']]])
 payload=('(pcb '+doc[1]+'\n'+'\n'.join(dump(i) for i in doc[2:])+')\n').replace('(string_quote __QUOTE__)','(string_quote ")').encode();out.write_bytes(gzip.compress(payload,mtime=0));raw.unlink();return dict(sha256=hashlib.sha256(payload).hexdigest(),board_sha256=hashlib.sha256(board.read_bytes()).hexdigest(),enabled_layers=names,GND_reference_layers=['Inner1','Inner6'],pin_identities=len(seen),nets=len(slow)+len(hold),protected_records=len(w)-1,full_span_drill_templates=list(map(val,vias)),slow_nets=list(map(val,slow)),notes='Inspection only. Never import a whole SES. DSN class name HOLD_OTHER is not a safety interlock; use an explicit net/shape whitelist in any prospective SES re-import. No external routing performed.')
if __name__=='__main__':print(json.dumps(run(*map(Path,sys.argv[1:3])),indent=1))
