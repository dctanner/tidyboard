"""Reuse the unchanged low-Z current cases and mesher, rebinding its explicit input identity guard to the reviewed audio native bytes."""
import os
from pathlib import Path
mode=os.environ['AUDIO_MESH'];assert mode in ('feed','fr-loop');p=Path('review/lowz-select')/(mode+'.py');src=p.read_text();old='hardware/lowz-select/tidyboard.kicad_pcb';assert src.count(old)==1;src=src.replace(old,'hardware/audio-select/tidyboard.kicad_pcb');src=src.replace('24349a6b59d3e1578b27f195ba7f1bd11bf39106ea1cc164cc27186e4ed1d3fd','90394a26a1a07f6f98aa0972130e6511ef3bd14f0c0ec08f26de5a642e4209ac');exec(compile(src,str(p),'exec'),{'__name__':'__main__','__file__':str(p.resolve())})
