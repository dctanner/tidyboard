"""Independent servo section: (symbol, value, footprint, pad nets, schematic position).
Positions are in 1.27-mm grid units on a landscape A3 drawing. Integration TP lands
are copper joins/test access, not power-input connectors.
"""
R='Resistor_SMD:R_0603_1608Metric'; C='Capacitor_SMD:C_0603_1608Metric'; C8='Capacitor_SMD:C_0805_2012Metric'
DBV='Package_TO_SOT_SMD:SOT-23-5'; DBZ='Package_TO_SOT_SMD:SOT-23'
D='Diode_SMD:D_SOD-323'; J='Connector_Molex:Molex_SPOX_5267-03A_1x03_P2.50mm_Vertical'
T='TestPoint:TestPoint_Pad_D1.0mm'; P='TestPoint:TestPoint_Pad_D2.5mm'
V='HOST_3V3'; B='SERVO_12V_SW'; G='GND'; TX='UART_SERVO_TX'; RX='UART_SERVO_RX'; S='SERVO_DATA'; A='BIAS_3V3'; K='BIAS_K'; O='OD_SINK'
parts={
'TP800':('PowerLand','Host logic rail',T,[V],28,26),
'TP801':('HostTxLand','Host TX',T,[TX],28,42),
'TP802':('Land','Host RX',T,[RX],28,58),
'TP803':('PowerLand','Protected motor rail',P,[B],28,74),
'TP804':('PowerLand','Motor return',P,[G],28,90),
'U800':('OpenDrain','SN74LVC1G07DBVR',DBV,[None,TX,G,O,V],101,46),
'U801':('Schmitt','SN74LVC1G17DBVR',DBV,[None,S,G,RX,V],220,46),
'R800':('R','47k',R,[V,TX],100,26),
'R801':('R','10R',R,[O,S],162,46),
'R802':('R','1k',R,[K,S],242,110),
'R803':('R','2.7k',R,[A,G],157,136),
'R804':('R','100k',R,[S,G],220,75),
'C800':('C','100n 16V',C,[V,G],100,75),
'C801':('C','100n 16V',C,[V,G],160,75),
'U802':('LDO','TLV76033DBZR',DBZ,[A,B,G],102,111),
'C802':('C','1u 50V X7R',C8,[B,G],88,136),
'C803':('C','1u 16V X7R',C,[A,G],122,155),
'D800':('Schottky','BAT54WS-7-F',D,[K,A],174,110),
'D801':('ESD','TPD1E05U06DYAR','Diode_SMD:D_SOD-523',[S,G],205,155),
'J800':('ServoPort','5267-03A',J,[G,B,S],267,157),
}
# Original library pin diagrams. Tuples: pad/name/type/x/y/direction (local y up).
p2=[('1','~','passive',-6,0,0),('2','~','passive',6,0,180)]
gates=[('1','NC','no_connect',-12,-4,0),('2','A','input',-12,0,0),('3','GND','power_in',12,-4,180),('4','Y','output',12,0,180),('5','VCC','power_in',12,4,180)]
symbols={
'R':p2, 'C':p2, 'Schottky':[('1','K','passive',6,0,180),('2','A','passive',-6,0,0)],
'ESD':[('1','IO','passive',-6,0,0),('2','GND','passive',6,0,180)],
'OpenDrain':[p if p[0]!='4' else ('4','Y','open_collector',12,0,180) for p in gates], 'Schmitt':gates,
'LDO':[('1','OUT','power_out',12,1,180),('2','IN','power_in',-12,1,0),('3','GND','power_in',12,-4,180)],
'ServoPort':[('1','GND','passive',-11,4,0),('2','V+','passive',-11,0,0),('3','DATA','bidirectional',-11,-4,0)],
}
for name,ptype in [('Land','passive'),('HostTxLand','output'),('PowerLand','power_out')]:symbols[name]=[('1','~',ptype,3,0,180)]
