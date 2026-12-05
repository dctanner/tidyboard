#!/usr/bin/env python3
from design import *
import csv
special={'R921':('Vishay','CRCW2512330RFKEG','1%, 1 W; derate for enclosure'), 'C911':('Panasonic','EEU-FR1E102','25 V ±20%; D10 L20 P5; Ceff>=720uF, ESR<=80mΩ at pulse bandwidth and temperature incl life'), 'D901':('Vishay','SMAJ13A-E3/61','unidirectional SMA, 13V VRWM; check input inductive energy'), 'D902':('Vishay','SS34-E3/57T','SMC 40V 3A; K at switched positive; negative transient catch, not brake'), 'SW900':('Omron','B3F-1000','momentary NO, grouped pad pairs 1/2'), 'C907':('TDK','C1608C0G1H332J080AA','C0G 3.3 nF 5%, dV/dt programming'), 'C905':('Murata','GRM32E X7R 1210 (qualify exact suffix)','47uF 25V: REQUIRE 35–52uF actual at 0–2.55V over temp/aging; aggregate timing-node leakage <=0.30uA'), 'C908':('Murata','GRM31C X7R 1206 (qualify exact suffix)','3.3uF 25V: REQUIRE 2.10–3.65uF effective at 0.6–2.75V over life')}
prec={904:'33K2',905:'10K',906:'332K',907:'37K4',908:'10K',909:'332K',918:'1K3',919:'100K',920:'10K'}
std={'4.70k':'4701','1.00k':'1001','910R':'9100','4.99k':'4991','330k':'3303','10.0k':'1002','22.0k':'2202','100k':'1003'}
with (root/'bom.csv').open('w') as f:
    w=csv.writer(f,lineterminator='\n');w.writerow(['Reference','Value','Footprint','Manufacturer','Order code or qualification family','Requirement']);
    for ref,p in sorted(parts.items()):
        if ref.startswith('TP'):continue
        if ref in special:a=special[ref]
        elif ref.startswith('R'):
            i=int(ref[1:]);a=('Yageo','RT0603BRD07'+prec[i]+'L','thin film 0.1%, <=25ppm/K') if i in prec else ('Panasonic','ERJ-3EKF'+std[p.value.split()[0]]+'V','0603 1%, 0.1 W; R912 use <=100ppm/K')
        elif ref.startswith('C'):
            a=('Murata',{'470n':'GRM21BR71H474K (family)','100n':'GRM188R71E104K (family)','1u':'GRM21BR71H105K (family)'}[p.value.split()[0]],'X7R ±10%, >=printed voltage. CIN>=0.33uF/COUT>=0.10uF effective at U900; verify bias/ESR and suffix')
        else:a=('Texas Instruments' if ref.startswith('U') else 'Diodes Inc.',p.value,'Exact grade/pinout; substitutes not approved')
        w.writerow([ref,p.value,p.fp,*a])
