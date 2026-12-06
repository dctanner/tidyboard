"""Historical --work comparison regression; optional exact private solve verification."""
import copy,sys
from pathlib import Path
from verify import bind_trial,read,P
for mesh in ('.15','.30'):
 row=read(Path(sys.argv[1])/f'joined_power-{mesh}.json' if len(sys.argv)>1 else P/f'trial-joined{mesh}.json.gz');bind_trial(row,mesh)
 mutated=copy.deepcopy(row);mutated['case']['run_steady'][0]['actual_drop_mV'][0]+=.001
 try:bind_trial(mutated,mesh)
 except ValueError:pass
 else:raise AssertionError('accepted changed private voltage')
print('PASS both original TE meshes bound; 1 µV mutation at unchanged currents/losses rejected on both')
