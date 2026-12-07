"""Reuse the unchanged low-Z current cases and mesher, rebinding its explicit input identity guard to the reviewed audio native bytes."""
import os
from pathlib import Path
mode=os.environ['AUDIO_MESH'];assert mode in ('feed','fr-loop');p=Path('review/lowz-select')/(mode+'.py');src=p.read_text();old='hardware/lowz-select/tidyboard.kicad_pcb';assert src.count(old)==1;src=src.replace(old,'hardware/audio-select/tidyboard.kicad_pcb');src=src.replace('24349a6b59d3e1578b27f195ba7f1bd11bf39106ea1cc164cc27186e4ed1d3fd','0c8f214a5c20dbc04d50c2459432fb164d15920b0e75873a4daf230c68a58803');exec(compile(src,str(p),'exec'),{'__name__':'__main__','__file__':str(p.resolve())})
