"""Bounded offline routing of whitelisted non-power, non-paired ordinary signals. Preserve all existing copper; import ONLY explicit new path/via objects. Run after fan + cleanup."""
from pathlib import Path
import hashlib,json,os,sys,uuid,re,subprocess,pcbnew as k
from sexpr import parse,kids,kid,val,dump
O=Path(os.environ['TMPDIR']);B=O/'project/tidyboard.kicad_pcb';b=k.LoadBoard(str(B));job=O/'router';job.mkdir(exist_ok=True);via='Via[0-7]_600:300_um';raw=job/'raw.dsn';dsn=job/'in.dsn';ses=job/'out.ses';SHA=lambda f:hashlib.sha256(f.read_bytes()).hexdigest();get=lambda p:parse(p.read_text().replace('(string_quote ")','(string_quote QQQ)')); netok=lambda n:bool(re.fullmatch(r'(?:GPIO\d+|FAN_PWM|TACHO|VBUS_EN|LED_NACT|POWER_LOW_N|SERVO_ENABLE|G9_(?:CLEAR|ARM|EN12|WARN_IN|HARD_IN)|/servo/SERVO_DATA|HOST_TX|HOST_RX|SD_DETECT|PCIE_N(?:RESET|WAKE|CLKREQ)|PCIE_PWR_EN)',n));V=lambda x,y:k.VECTOR2I(round(x*100),round(-y*100));
if sys.argv[1]=='export':
 assert k.ExportSpecctraDSN(b,str(raw));root=get(raw);network=kid(root,'network');structure=kid(root,'structure');wiring=kid(root,'wiring');nets=kids(network,'net');hold=[n[1] for n in nets if not netok(val(n[1]))];allowed=[n[1] for n in nets if netok(val(n[1]))];assert allowed and hold
 for c in kids(network,'class'):network.remove(c)
 network.extend([['class','HOLD',*hold],['class','ORDINARY',*allowed,['circuit',['use_via','"'+via+'"'],['use_layer','"Top Layer"','Inner2','Inner3','"Bottom Layer"']],['rule',['width','200'],['clearance','210']]]]);
 for l in kids(structure,'layer'):
  if val(l[1]) not in ('Top Layer','Inner2','Inner3','Bottom Layer'):kid(l,'type')[1]='power'
 for it in wiring[1:]:kid(it,'type')[1]='protect'
 dsn.write_text(dump(root).replace('(string_quote QQQ)','(string_quote ")')+'\n');(job/'scope.json').write_text(json.dumps({'sha':SHA(B),'dsn':SHA(dsn),'allowed':allowed},indent=1));print(len(allowed),'ordinary nets')
elif sys.argv[1]=='route':
 cli=Path(os.environ.get('FREEROUTING_CLI',str(Path.home()/'.local/opt/freerouting-cli-2.6.0/freerouting-cli')));assert SHA(cli)=='b2f9227b9fca5f63b0f48b678fc269b86fb8fd36ccc35e538e16ba069f6d3e65';(job/'tmp').mkdir(exist_ok=True);subprocess.run(['bwrap','--unshare-all','--die-with-parent','--clearenv','--setenv','HOME','/tmp','--setenv','LANG','C.UTF-8','--setenv','PATH','/usr/bin:/bin','--ro-bind','/usr','/usr','--symlink','usr/lib','/lib','--symlink','usr/lib64','/lib64','--ro-bind',str(cli),'/router','--bind',str(job),'/work','--bind',str(job/'tmp'),'/tmp','--dev','/dev','--proc','/proc','--chdir','/work','/router','-de','/work/in.dsn','-do','/work/out.ses','-mp','3','-mt','1','-inc','HOLD','--usage_and_diagnostic_data.disable_analytics=true','--router.optimizer.enabled=false','--router.fanout.enabled=false','--router.automatic_neckdown=false'],timeout=200,check=True)
else:
 scope=json.loads((job/'scope.json').read_text());assert scope['sha']==SHA(B) and scope['dsn']==SHA(dsn);r=kid(get(ses),'routes');assert kid(r,'resolution')==['resolution','um','10'];cnt={};lays={'Top Layer':k.F_Cu,'Inner2':k.In2_Cu,'Inner3':k.In3_Cu,'Bottom Layer':k.B_Cu};
 for net in kids(kid(r,'network_out'),'net'):
  n=val(net[1]);
  if not netok(n):continue
  nc=b.FindNet(n).GetNetCode();objs=[]
  for w in net[2:]:
   if kids(w,'type')==[['type','protect']]:continue
   if w[0]=='wire':
    p=kid(w,'path'); l=lays[val(p[1])];assert float(p[2])==2000,p[:3];coords=[V(float(x),float(y)) for x,y in zip(p[3::2],p[4::2])];
    for a,z in zip(coords,coords[1:]):
     if a==z:continue
     t=k.PCB_TRACK(b);t.SetStart(a);t.SetEnd(z);t.SetWidth(200000);t.SetLayer(l);objs.append(t)
   elif w[0]=='via':
    assert val(w[1])==via;t=k.PCB_VIA(b);t.SetPosition(V(float(w[2]),float(w[3])));t.SetViaType(k.VIATYPE_THROUGH);t.SetWidth(600000);t.SetDrill(300000);objs.append(t)
   else:raise ValueError(w[0])
  for i,t in enumerate(objs):t.SetNetCode(nc);t.SetUuid(k.KIID(str(uuid.uuid5(uuid.NAMESPACE_URL,'eight-core/ordinary/'+n+str(i)))));b.Add(t)
  cnt[n]=len(objs)
 b.BuildConnectivity();k.ZONE_FILLER(b).Fill(b.Zones());assert k.SaveBoard(str(B),b);print(cnt)
