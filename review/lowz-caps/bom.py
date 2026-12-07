"""Run manufacturing/final full board reconciliation against independent selected part rows."""
from pathlib import Path
import csv,sys,shutil,tempfile,importlib.util
D=Path(__file__).resolve().parent;R=D.parents[1];F=R/'manufacturing/final';W=Path(sys.argv[1]).resolve();W.mkdir(exist_ok=True,parents=True);H=R/'hardware/compact-bias';module=importlib.util.spec_from_file_location('reconcile',F/'reconcile.py');m=importlib.util.module_from_spec(module);module.loader.exec_module(m)
sel=m.indexed(m.readcsv(R/'review/compact-bias/evidence/selections.csv'),'ref');delta=m.readcsv(D/'selections-delta.csv');sel.update({r['ref']:r for r in delta});m.writecsv(W/'selections.csv',list(sel.values()));catalog=m.readcsv(F/'catalog.csv')+m.readcsv(D/'catalog-delta.csv');m.writecsv(W/'catalog.csv',catalog);m.HERE=W;m.run(H/'tidyboard.kicad_pcb',H/'tidyboard.kicad_sch',W,W/'selections.csv')
