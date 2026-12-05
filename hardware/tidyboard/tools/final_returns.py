"""Three dedicated conventional tented GND vias outside lands, adjacent to final terminal fields.
Use actual filled plane shapes and final CAD DRC/CAM; do not change differential copper or insert floating stitches.
"""
from gct_port import P,k,V,uid
LOC=[('CN2-CLK',154.383,89.0855),('GCT-TX',174.14,98.582),('GCT-RX',173.34,103.232)]
def run():
 b=k.LoadBoard(str(P));added=[]
 for tag,x,y in LOC:
  q=V(x,y);assert all(any(z.IsOnLayer(l) and z.GetNetname()=='GND' and z.HitTestFilledArea(l,q) for z in b.Zones()) for l in (k.In1_Cu,k.In4_Cu));t=k.PCB_VIA(b);t.SetPosition(q);t.SetUuid(k.KIID(uid('ground-'+tag)));t.SetViaType(k.VIATYPE_THROUGH);t.SetWidth(550000);t.SetDrill(250000);t.SetNetCode(b.FindNet('GND').GetNetCode());t.SetFrontTentingMode(k.TENTING_MODE_TENTED);t.SetBackTentingMode(k.TENTING_MODE_TENTED);b.Add(t);added.append(t)
 k.ZONE_FILLER(b).Fill(b.Zones());b.BuildConnectivity();assert all(b.GetConnectivity().IsConnectedOnLayer(t,l) for t in added for l in (k.In1_Cu,k.In4_Cu));assert k.SaveBoard(str(P),b,True)
if __name__=='__main__':run()
