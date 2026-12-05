"""Offline tests: recycled symbol UUID, annotation change, changed value, duplicate and orphan."""
import csv
import tempfile
import unittest
from pathlib import Path
from xml.etree import ElementTree as ET
from audit import infer_map,reconcile

class MapTests(unittest.TestCase):
    def test_identity_and_negative_controls(self):
        with tempfile.TemporaryDirectory() as tmp:
            tmp=Path(tmp)
            def doc(name,parts):
                root=ET.Element('export');cs=ET.SubElement(root,'components')
                for uid,ref,val,fp in parts:
                    c=ET.SubElement(cs,'comp',ref=ref)
                    for k,v in [('value',val),('footprint',fp),('tstamps',uid)]: ET.SubElement(c,k).text=v
                path=tmp/(name+'.xml');ET.ElementTree(root).write(path);return path
            a=doc('a',[('u','C530','100p','0402')]);b=doc('b',[('u','C530','220u','2917')]);final=doc('f',[('u','C74','100p','0402'),('u','C78','220u','2917')]);mp=tmp/'map.csv'
            infer_map({'a':a,'b':b},final,mp);lookup={('a','C530'):dict(value='100p',footprint='0402',purpose='review for fit',supplier_code='A'),('b','C530'):dict(value='220u',footprint='2917',purpose='review for fit',supplier_code='B')}
            rows,errors=reconcile(final,mp,lookup);self.assertEqual([],errors);self.assertEqual([(r['final_ref'],r['supplier_code']) for r in rows],[('C74','A'),('C78','B')]);
            altered=doc('changed',[('u','C74','100n','0402'),('x','R1','10R','0603')]);rows,errors=reconcile(altered,mp,lookup);self.assertEqual(len(errors),3);self.assertFalse(any(r['supplier_code'] for r in rows))
            mp.write_text('scope,ref,final_ref\na,C530,C74\nb,C530,C74\n');self.assertRaises(AssertionError,reconcile,final,mp,lookup)

if __name__=='__main__':unittest.main()
