"""Signed 1 A Kelvin-to-terminal six-foil DC resistance calculation, no ESR/ESL or terminal thermal qualification. Export/solve as compact-bias/feed.py."""
from pathlib import Path
p=Path('review/compact-bias/feed.py').resolve();s=p.read_text();a=s.index("assert rev==board_sha(str(root/'hardware/compact-bias");e=s.index('allpins=set(',a);s=s[:a]+'''assert rev==board_sha(str(root/'hardware/lowz-select/tidyboard.kicad_pcb'))=='24349a6b59d3e1578b27f195ba7f1bd11bf39106ea1cc164cc27186e4ed1d3fd'
cases={'brake_current_into_FR':[('J800.2','C911.1',1.),('C911.2','J800.1',1.)], 'negative_clamp_return':[('J800.1','D902.2',1.),('D902.1','J800.2',1.)]}
'''+s[e:];exec(compile(s,str(p),'exec'),{'__name__':'__main__','__file__':str(p)})
