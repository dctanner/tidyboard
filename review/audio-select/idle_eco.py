"""Three same-package R substitutions. Leave every prefilled polygon, child UUID, placement and copper object byte-identical; fail on any other input revision."""
from pathlib import Path
import hashlib
from design import parts,project
p=Path(project)/'tidyboard.kicad_pcb';s=p.read_bytes();assert hashlib.sha256(s).hexdigest()=='0c8f214a5c20dbc04d50c2459432fb164d15920b0e75873a4daf230c68a58803';blocks=s.split(b'\n\t(footprint ')
for r in ('R1002','R1003','R1007'):
 ix,=[i for i,z in enumerate(blocks) if f'(property "Reference" "{r}"'.encode() in z];z=blocks[ix]
 for prop,old,new in [('Value','100k',parts[r]['val']),('MPN','RC0402FR-07100KL',parts[r]['mpn'])]:
  a,b=[f'(property "{prop}" "{t}"'.encode() for t in (old,new)];assert z.count(a)==1;z=z.replace(a,b)
 blocks[ix]=z
p.write_bytes(b'\n\t(footprint '.join(blocks));print(hashlib.sha256(p.read_bytes()).hexdigest())
