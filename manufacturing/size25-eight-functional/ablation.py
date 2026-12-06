"""Serialize the no-extra-foil control as a true JLC06161H-3313 six-layer native. Only applicable BEFORE distribution sheets or extra crossings; reject if either proposed signal/plane foil contains any conductor except through-pad/barrel annuli."""
from pathlib import Path
import re,sys,hashlib
from cells import k,S,SHA
from fabstack import native

def six(src,dst):
 b=k.LoadBoard(str(src));assert b.GetCopperLayerCount()==8 and not [t for t in b.GetTracks() if t.GetClass()!='PCB_VIA' and t.GetLayer() in (k.In2_Cu,k.In5_Cu)] and not [z for z in b.Zones() if z.IsOnLayer(k.In2_Cu) or z.IsOnLayer(k.In5_Cu)];assert S.resolve()!=dst.resolve() and src.resolve()!=dst.resolve();assert hashlib.sha256(S.read_bytes()).hexdigest()==SHA;s=src.read_text();old=S.read_text();mapping={'In3.Cu':'In2.Cu','In4.Cu':'In3.Cu','In6.Cu':'In4.Cu'}
 a=s.index('\n\t(layers');b=s.index('\n\t\t(pad_to_mask_clearance',a);i=old.index('\n\t(layers');j=old.index('\n\t\t(pad_to_mask_clearance',i);tail=s[b:];assert not re.search(r'"In[25]\.Cu"',tail);s=s[:a]+old[i:j]+re.sub(r'"In[346]\.Cu"',lambda m:'"'+mapping[m[0][1:-1]]+'"',tail);dst.write_text(s);b=k.LoadBoard(str(dst));assert b.GetCopperLayerCount()==6;b.BuildConnectivity();k.ZONE_FILLER(b).Fill(b.Zones());assert k.SaveBoard(str(dst),b);assert native(dst)['name']=='JLC06161H-3313'
if __name__=='__main__':six(*map(Path,sys.argv[1:3]))
