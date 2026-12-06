from pathlib import Path
import json
import pcbnew as k
L=[k.F_Cu,k.In1_Cu,k.In2_Cu,k.In3_Cu,k.In4_Cu,k.B_Cu];pt=lambda x,y:k.VECTOR2I(round(x*1e6),round(y*1e6))
def insert(b,n,row):
 if len(row)==2:
  t=k.PCB_VIA(b);t.SetPosition(pt(*row));small=row[0]>=197 or (n in ('G9_OV12','SUP_PG','SUP_OUT_DIV') and row[0]<173 and row[1]<116);t.SetWidth(500000 if small else 600000);t.SetDrill(250000 if small else 300000);t.SetViaType(k.VIATYPE_THROUGH);t.SetLayerPair(k.F_Cu,k.B_Cu)
 else:
  l,x,y,xx,yy=row;t=k.PCB_TRACK(b);t.SetWidth(200000);t.SetStart(pt(x,y));t.SetEnd(pt(xx,yy));t.SetLayer(L[l]);
 t.SetNet(b.FindNet(n));b.Add(t);return t

def apply(bp,fn):
 b=k.LoadBoard(str(bp));rows=json.loads(Path(fn).read_text());
 for n,row in rows:insert(b,n,row)
 for z in b.Zones():z.UnFill()
 k.ZONE_FILLER(b).Fill(b.Zones());k.SaveBoard(str(bp),b)
