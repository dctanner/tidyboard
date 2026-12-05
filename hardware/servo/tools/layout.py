#!/usr/bin/env python3
"""Build the routed servo placement coupon with the KiCad 10 pcbnew binding.
Route coordinates are relative to section top-left. Parent replaces the outline
and joins TP lands and ground plane when integrating. No standalone power inlet.
"""
from pathlib import Path
from uuid import uuid5,NAMESPACE_URL
import os
import pcbnew as k
from design import *
root=Path(__file__).resolve().parents[1];b=k.BOARD();b.SetCopperLayerCount(2)
def v(x,y):return k.VECTOR2I(k.FromMM(100+x),k.FromMM(80+y))
def mm(n):return k.FromMM(n)
def u(r):return str(uuid5(NAMESPACE_URL,'tidyboard/servo/'+r))
pl={'J800':(5,5,0),'TP803':(7.5,17,0),'TP804':(3.7,17,0),'U802':(12,15,0),'C802':(11.25,18.6,0),'C803':(14.9,12,0),'R803':(14.9,16.9,0),'D800':(11.8,11.6,180),'R802':(12.8,9,180),
'D801':(9.9,8.4,180),'U800':(21,7,0),'U801':(20,13,0),'R801':(24.6,7.95,0),'R800':(18.8,2.5,180),'C800':(22.3,3.8,0),'C801':(23.8,12.05,0),'R804':(18.2,10,180),'TP800':(27.5,3,0),'TP801':(16.5,4.6,0),'TP802':(27.5,15,0)}
refs={};nobj={};padpt={}
for r,(n,val,fp,nets,*_) in parts.items():
 lib,name=fp.split(':'); f=k.FootprintLoad(str(Path(os.environ['KICAD10_FOOTPRINT_DIR'])/(lib+'.pretty')),name)
 f.SetFPID(k.LIB_ID(lib,name));f.SetReference(r);f.SetValue(val);x,y,a=pl[r];f.SetPosition(v(x,y));f.SetOrientationDegrees(a);f.SetPath(k.KIID_PATH('/'+u(r)));f.SetSheetfile('servo.kicad_sch');f.SetSheetname('');f.Reference().SetVisible(False)
 for p in f.Pads():
  num=int(p.GetNumber());net=nets[num-1] or f'unconnected-({r}-NC-Pad1)'
  if net not in nobj:
   obj=k.NETINFO_ITEM(b,net if net.startswith('unconnected-') else '/'+net);b.Add(obj);nobj[net]=obj
  p.SetNet(nobj[net]);p.SetPinFunction(symbols[n][num-1][1]);p.SetPinType(symbols[n][num-1][2]);pos=p.GetPosition();padpt[f'{r}.{num}']=(round(k.ToMM(pos.x)-100,5),round(k.ToMM(pos.y)-80,5))
 b.Add(f);refs[r]=f
F=k.F_Cu;Btm=k.B_Cu
corners=[(0,0),(30,0),(30,21),(0,21)]
for i,pt in enumerate(corners):
 l=k.PCB_SHAPE();l.SetShape(k.SHAPE_T_SEGMENT);l.SetLayer(k.Edge_Cuts);l.SetStart(v(*pt));l.SetEnd(v(*corners[(i+1)%4]));l.SetWidth(mm(.05));b.Add(l)
def pt(p):return padpt[p] if isinstance(p,str) else p
def route(net,*pts,w=.25,layer=F):
 for a,c in zip(pts,pts[1:]):
  assert a!=c
  t=k.PCB_TRACK(b);t.SetStart(v(*pt(a)));t.SetEnd(v(*pt(c)));t.SetWidth(mm(w));t.SetNet(nobj[net]);t.SetLayer(layer);b.Add(t)
def via(net,xy):
 t=k.PCB_VIA(b);t.SetPosition(v(*pt(xy)));t.SetWidth(mm(.65));t.SetDrill(mm(.3));t.SetNet(nobj[net]);b.Add(t)
# Matched short power & return paths (dedicated front copper, not thermal spokes).
route(B,'TP803.1','J800.2',w=1.6);route(G,'TP804.1',(3.7,7),(5,5.7),'J800.1',w=1.6)
route(B,'TP803.1',(8.55,15.95),'U802.2',w=.45);route(B,'TP803.1',(9.1,18.6),'C802.1',w=.45)
# Bias regulator output and its load, oriented anode towards regulated rail.
route(A,'U802.1',(11.0625,12.9625),'D800.2',w=.35);route(A,'U802.1',(12.075,14.05),'C803.1',w=.35)
route(A,'U802.1',(10.6,14.05),(10.05,14.6));via(A,(10.05,14.6));via(A,(13.5,17.5));route(A,(10.05,14.6),(10.6,14.6),(13.5,17.5),layer=Btm);route(A,(13.5,17.5),'R803.1')
route(K,'D800.1',(13.625,10.825),'R802.1');route(S,'R802.2',(11.375,8.4),'D801.1');route(S,'D801.1',(10.6,5.6),'J800.3');
# Star-free data spine: short tap at R802 continuation to receiver and TX sink.
route(S,'R802.2',(13.425,7.55),(17,7.55),(19.025,9.575),'R804.1');route(S,'R804.1',(17.5,11.525),(17.5,12.50),(18,13),'U801.2');route(S,'R804.1',(20.6,10),(21.55,10.95),(23.5,10.95),(25.425,9.025),'R801.2')
route(O,'U800.4','R801.1');route(TX,'TP801.1',(16.5,5.0),(18.5,7),'U800.2');route(TX,'TP801.1',(16.5,3.975),'R800.2')
route(RX,'U801.4',(24.95,13.95),(26,15),'TP802.1');route(V,'U801.5','C801.1');route(V,'U800.5',(22.1375,4.4125),'C800.1');route(V,'R800.1',(20.225,2.5),'C800.1')
for point,src in [((22.95,13.05),'C801.1'),((21.5,2.85),'C800.1'),((26.55,3),'TP800.1')]:via(V,point);route(V,src,point)
route(V,(21.5,2.85),(26.4,2.85),(26.55,3),layer=Btm);route(V,(26.55,3),(26.55,9.45),(22.95,13.05),layer=Btm)
# Short bypass returns to uninterrupted lower-side ground fill.
for p,xy in [('D801.2',(9.2,9.1)),('U800.3',(19.75,8.85)),('U801.3',(18.8,14.9)),('U802.3',(13.9,15)),('C803.2',(16.55,12)),('C802.2',(13.2,18.6)),('C801.2',(25.45,12)),('C800.2',(23.95,3.8)),('R803.2',(16.6,16.9)),('R804.2',(16.5,10))]:route(G,p,xy);via(G,xy)
for layer in [F,Btm]:
 z=k.ZONE(b);z.SetLayer(layer);z.SetNet(nobj[G]);z.SetLocalClearance(mm(.25));z.SetMinThickness(mm(.25));z.SetPadConnection(k.ZONE_CONNECTION_FULL);z.Outline().NewOutline()
 for xy in corners:z.Outline().Append(v(*xy))
 b.Add(z)
def silk(txt,xy,size=.8):
 t=k.PCB_TEXT(b);t.SetText(txt);t.SetTextSize(k.VECTOR2I(mm(size),mm(size)));t.SetTextThickness(mm(.14));t.SetPosition(v(*xy));t.SetLayer(k.F_SilkS);b.Add(t)
silk('1:G  2:12V  3:D',(7.4,1.05));silk('G',(3.7,19.4));silk('12V',(7.5,19.4));silk('TX',(15.1,4.6));silk('RX',(27.5,16.55));silk('3V3',(27.5,1.45));silk('SERVO UART  /  ENG',(21.4,19.5),.8)
k.ZONE_FILLER(b).Fill(b.Zones());k.SaveBoard(str(root/'servo.kicad_pcb'),b)
