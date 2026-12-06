#!/usr/bin/env python3
"""Surgical carrier substitutions. No zone rewrite or footprint move. Idempotent."""
import argparse
from pathlib import Path
p=argparse.ArgumentParser();p.add_argument('project',type=Path);args=p.parse_args()
for name,n in [('guard.kicad_sch',2),('GuardSymbols.kicad_sym',1),('tidyboard.kicad_pcb',1),('servo12.kicad_sch',1)]:
 path=args.project/name;s=path.read_text()
 pairs=[('1.30k 0.1%','750R 0.1%'),('3.3u 25V X7R','1n C0G 5%')] if 'servo12' not in name else [('2 A continuous target, 3 A brief. 400 kHz, 15 mΩ current sense. PG and CC status unused. Do not connect an actuator before regen testing.','Mobile: 2.5 A motor, 3 A slot only. 400 kHz, 15 mOhm slow CC. Requires motor governor and qualified regen.')]
 for old,new in pairs:
  assert s.count(old)+s.count(new)==n,(name,old,n);s=s.replace(old,new)
 path.write_text(s)
