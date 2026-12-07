"""Negative receipt tests only. Never alter CAD or the authoritative evidence."""
import gzip,json,shutil,subprocess,sys,tempfile,unittest
from pathlib import Path
D=Path(__file__).resolve().parent

class Gate(unittest.TestCase):
    def invoke(self,root,*args):
        return subprocess.run([sys.executable,'-B',str(D/'verify.py'),'--evidence',str(root),*args],text=True,capture_output=True)

    def test_public_and_release(self):
        self.assertEqual(self.invoke(D/'evidence').returncode,0)
        refused=self.invoke(D/'evidence','--release');self.assertNotEqual(refused.returncode,0);self.assertIn('REFUSED',refused.stderr)

    def test_wrong_native_and_missing_copper_and_idle_only_summary(self):
        with tempfile.TemporaryDirectory() as tmp:
            dst=Path(tmp)/'e';shutil.copytree(D/'evidence',dst);p=dst/'summary.json';s=json.loads(p.read_bytes())
            for name,change in [('wrong board',{'native_sha256':'0'*64}),('missing CAM',{'registered_artifacts':{}}),('idle-only voltage span',{'boost_V':[5.2,5.3]})]:
                with self.subTest(name=name):
                    p.write_text(json.dumps(s|change));self.assertNotEqual(self.invoke(dst).returncode,0)
            p.write_text(json.dumps(s));p=dst/'hot-fine.json.gz';r=json.loads(gzip.decompress(p.read_bytes()));row=next(x for x in r['rows'] if x['loaded'] and x['CM5_A']==2.95 and x['VCONN1_A']==.211);row['contact_volts_lo']['cc611']=4.7;p.write_bytes(gzip.compress(json.dumps(r).encode()));self.assertNotEqual(self.invoke(dst).returncode,0)

if __name__=='__main__':unittest.main()
